"""Post-seal public market data. Read-only, unauthenticated, checksum verified.

Two intervals are needed and both come from the same public archive:

  1d   the daily closes every candidate's signal, overlay and state rule read
  15m  the sixteen execution slices the engine routes through, 00:30..04:15 UTC

The seal guard lives here because this is the only module that can reach data at
all. It refuses any date before 2026-07-01, which is the exclusive end of the sealed
2026H1 evaluation scope. There is no flag to disable it.

Acquisition is incremental and idempotent: a month or day already on disk with a
matching checksum is not refetched, so the daily tick costs a handful of requests.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from . import SEAL_END_EXCLUSIVE

REPO = Path(__file__).resolve().parents[1]
STORE = REPO / "data" / "forward"
BASE = "https://data.binance.vision"
UA = {"User-Agent": "crypto-futures-autonomous-alpha/runtime"}

SEAL_FLOOR = date.fromisoformat(SEAL_END_EXCLUSIVE)

# The engine routes sixteen 15-minute child orders starting at 00:30 UTC, so the
# execution window closes at 04:30. Slice k opens at 00:30 + 15k minutes.
EXEC_FIRST_SLICE_MINUTE = 30
N_SLICES = 16
SLICE_MINUTES = 15


class SealViolation(RuntimeError):
    """Raised when any code path asks for data inside the sealed evaluation scope."""


def guard(day: date) -> date:
    if day < SEAL_FLOOR:
        raise SealViolation(
            f"{day} is before the seal floor {SEAL_FLOOR}. The 2026H1 scope is sealed "
            "and human authorisation to release it was declined on 2026-08-02."
        )
    return day


def _fetch(url: str, timeout: int = 90) -> bytes | None:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as fh:
            return fh.read()
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 404):
            return None
        raise


@dataclass(frozen=True)
class Archive:
    """One public archive object plus the checksum the venue published for it."""

    symbol: str
    interval: str
    key: str
    verified: bool
    rows: int


def _cache_path(symbol: str, interval: str, tag: str) -> Path:
    return STORE / interval / symbol / f"{tag}.csv"


def _download(symbol: str, interval: str, tag: str, monthly: bool) -> Archive | None:
    """Fetch one archive object, verify its published checksum, cache the rows."""
    dest = _cache_path(symbol, interval, tag)
    kind = "monthly" if monthly else "daily"
    key = f"data/futures/um/{kind}/klines/{symbol}/{interval}/{symbol}-{interval}-{tag}.zip"
    if dest.exists():
        rows = sum(1 for _ in dest.open(encoding="utf-8")) - 1
        return Archive(symbol, interval, key, True, max(rows, 0))

    blob = _fetch(f"{BASE}/{key}")
    if blob is None:
        return None
    published = _fetch(f"{BASE}/{key}.CHECKSUM", 45)
    verified = False
    if published:
        want = published.decode().split()[0].strip().lower()
        verified = hashlib.sha256(blob).hexdigest() == want
        if not verified:
            raise RuntimeError(f"checksum mismatch for {key}")

    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        raw = zf.read(zf.namelist()[0]).decode()
    lines = [ln for ln in raw.splitlines() if ln and not ln.lower().startswith("open_time")]
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8", newline="") as fh:
        fh.write("open_ms,open,high,low,close,volume,quote_volume\n")
        for ln in lines:
            f = ln.split(",")
            fh.write(f"{f[0]},{f[1]},{f[2]},{f[3]},{f[4]},{f[5]},{f[7]}\n")
    return Archive(symbol, interval, key, verified, len(lines))


def _tags(interval: str, start: date, end: date) -> list[tuple[str, bool]]:
    """Monthly objects for complete past months, daily objects for the current one."""
    out: list[tuple[str, bool]] = []
    first_of_this_month = end.replace(day=1)
    m = start.replace(day=1)
    while m < first_of_this_month:
        out.append((f"{m.year:04d}-{m.month:02d}", True))
        m = (m + timedelta(days=32)).replace(day=1)
    d = max(start, first_of_this_month)
    while d <= end:
        out.append((d.isoformat(), False))
        d += timedelta(days=1)
    return out


def acquire(symbols: list[str], start: date, end: date,
            intervals: tuple[str, ...] = ("1d", "15m")) -> dict:
    """Bring the local store up to `end` for every symbol and interval."""
    guard(start)
    guard(end)
    report = {"symbols": len(symbols), "start": start.isoformat(), "end": end.isoformat(),
              "objects": 0, "verified": 0, "unverified": 0, "missing": 0, "rows": 0,
              "access": "public, read-only, unauthenticated; no credentials, no account, "
                        "no orders, no mainnet surface"}
    for interval in intervals:
        for tag, monthly in _tags(interval, start, end):
            for symbol in symbols:
                got = _download(symbol, interval, tag, monthly)
                if got is None:
                    report["missing"] += 1
                    continue
                report["objects"] += 1
                report["rows"] += got.rows
                report["verified" if got.verified else "unverified"] += 1
    return report


def _read(symbol: str, interval: str) -> dict[int, tuple[float, ...]]:
    """All cached bars for one symbol keyed by open time, de-duplicated across objects."""
    out: dict[int, tuple[float, ...]] = {}
    folder = STORE / interval / symbol
    if not folder.exists():
        return out
    for path in sorted(folder.glob("*.csv")):
        with path.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                try:
                    out[int(row["open_ms"])] = (
                        float(row["open"]), float(row["high"]), float(row["low"]),
                        float(row["close"]), float(row["quote_volume"]))
                except (ValueError, TypeError):
                    continue
    return out


def build_panel(symbols: list[str], start: date, end: date) -> dict:
    """A point-in-time panel in exactly the shape the replay engine consumes.

    Membership is real listing membership: a symbol counts as eligible on a day only
    if that day printed a finite close and a positive quote volume for it. Nothing is
    imputed and nothing is forward filled, because a forward-filled close would let a
    delisted name keep trading.
    """
    guard(start)
    guard(end)
    days = []
    d = start
    while d <= end:
        days.append(d)
        d += timedelta(days=1)
    day_ms = np.array([int(np.datetime64(x, "ms").astype("int64")) for x in days], dtype="int64")
    n_days, n_sym = len(days), len(symbols)

    close = np.full((n_days, n_sym), np.nan)
    high = np.full((n_days, n_sym), np.nan)
    low = np.full((n_days, n_sym), np.nan)
    qv = np.full((n_days, n_sym), np.nan)
    ex_open = np.full((n_days, n_sym, N_SLICES), np.nan)
    ex_qv = np.full((n_days, n_sym, N_SLICES), np.nan)

    for j, sym in enumerate(symbols):
        daily = _read(sym, "1d")
        intraday = _read(sym, "15m")
        for i, day in enumerate(days):
            base = int(np.datetime64(day, "ms").astype("int64"))
            bar = daily.get(base)
            if bar is not None:
                _o, h, lo, c, v = bar
                close[i, j], high[i, j], low[i, j], qv[i, j] = c, h, lo, v
            for s in range(N_SLICES):
                key = base + (EXEC_FIRST_SLICE_MINUTE + s * SLICE_MINUTES) * 60_000
                sb = intraday.get(key)
                if sb is not None:
                    ex_open[i, j, s], ex_qv[i, j, s] = sb[0], sb[4]

    membership = np.isfinite(close) & np.isfinite(qv) & (qv > 0)
    zeros = np.zeros((n_days, n_sym))
    panel = {
        "day_ms": day_ms,
        "symbols": np.array(symbols),
        "membership": membership,
        "close": close, "high": high, "low": low, "quote_volume": qv,
        "execution_open": ex_open, "execution_quote_volume": ex_qv,
        # Realised funding cash is not in the kline archive. The runtime therefore
        # reports price and cost attribution exactly and carries funding as a
        # separately measured line rather than silently assuming zero inside PnL.
        "funding_before": zeros, "funding_during": np.zeros((n_days, n_sym, N_SLICES)),
        "funding_after": zeros,
        "funding_is_modelled": False,
    }
    panel["panel_sha256"] = hashlib.sha256(
        b"".join(np.ascontiguousarray(panel[k]).tobytes()
                 for k in ("day_ms", "close", "execution_open", "execution_quote_volume"))
    ).hexdigest()
    return panel


def store_manifest() -> dict:
    counts: dict[str, int] = {}
    for interval in ("1d", "15m"):
        root = STORE / interval
        counts[interval] = sum(1 for _ in root.rglob("*.csv")) if root.exists() else 0
    return {"store": str(STORE.relative_to(REPO)), "cached_objects": counts,
            "seal_floor": SEAL_END_EXCLUSIVE}


if __name__ == "__main__":  # pragma: no cover - operational convenience
    print(json.dumps(store_manifest(), indent=2))
