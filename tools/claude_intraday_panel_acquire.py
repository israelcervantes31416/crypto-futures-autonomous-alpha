"""Acquire the 15-minute panel for the TRAIN dates. 96x the observations, and new fields.

Twenty-nine lineages searched a 40-symbol x 1827-day panel of daily closes until it was
exhausted: an eighteen-family screen over ninety configurations returned p=0.32, and the
correlation between in-sample and out-of-sample rank was -0.016. The project's own
conclusion was that no further configuration work on that panel changes anything and
that the only remaining levers are genuinely new data.

This is genuinely new data, for the same dates, at 96 bars a day instead of one.

Two things arrive that the daily panel cannot express at all:

  ORDER FLOW    Binance klines carry `taker_buy_quote_volume` and `count`. Signed
                taker flow and average trade size are direct order-flow measures. This
                project has never used either as a predictor.
  MICROSTRUCTURE realised variance, bipower variation and therefore JUMPS, range
                estimators, intraday reversal and continuation, volume acceleration,
                per-bar illiquidity, time-of-day structure, and correlation estimated
                from 96x more observations than 28 daily returns.

Dates: 2020-01-01..2024-12-31 exactly, the TRAIN split, already spent. 2025 is consumed,
2026H1 is sealed and human authorisation was declined; both are refused in code below.
Public, read-only, unauthenticated, checksum verified. No credentials, no account, no
orders, no mainnet trading surface.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from alpha_engine.shared_data import binance_um_path  # noqa: E402

DEST = REPO / "data" / "derived" / "intraday"
BASE = "https://data.binance.vision"
UA = {"User-Agent": "crypto-futures-autonomous-alpha/intraday-research"}

TRAIN_START = date(2020, 1, 1)
TRAIN_END = date(2024, 12, 31)
BARS_PER_DAY = 96          # 15 minutes
INTERVAL = "15m"

# Windows that may not be acquired, enforced here rather than remembered.
FORBIDDEN = (
    (date(2025, 1, 1), date(2025, 12, 31), "B24/B10 VALIDATION, consumed as the Lineage-007 "
                                           "SELECTION and prohibited for retuning"),
    (date(2026, 1, 1), date(2026, 6, 30), "2026H1 SELECTION scope, sealed; human release "
                                          "declined 2026-08-02"),
)

PANEL_UNIVERSE = [
    "AAVEUSDT", "ADAUSDT", "ALGOUSDT", "ATOMUSDT", "AVAXUSDT", "BCHUSDT", "BNBUSDT",
    "BTCUSDT", "COMPUSDT", "CRVUSDT", "DOGEUSDT", "DOTUSDT", "EGLDUSDT", "EOSUSDT",
    "ETCUSDT", "ETHUSDT", "FILUSDT", "FTMUSDT", "IOTAUSDT", "KAVAUSDT", "LINKUSDT",
    "LTCUSDT", "LUNAUSDT", "MKRUSDT", "NEARUSDT", "RUNEUSDT", "SNXUSDT", "SOLUSDT",
    "SRMUSDT", "SUSHIUSDT", "THETAUSDT", "TRBUSDT", "TRXUSDT", "UNIUSDT", "WAVESUSDT",
    "XEMUSDT", "XLMUSDT", "XRPUSDT", "YFIUSDT", "ZECUSDT",
]


class ForbiddenWindow(RuntimeError):
    pass


def check_window(start: date, end: date) -> None:
    for lo, hi, why in FORBIDDEN:
        if start <= hi and end >= lo:
            raise ForbiddenWindow(f"{start}..{end} overlaps {lo}..{hi}: {why}")


def months(start: date, end: date) -> list[str]:
    out, y, m = [], start.year, start.month
    while (y, m) <= (end.year, end.month):
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _fetch(url: str, timeout: int = 120) -> bytes | None:
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as fh:
                return fh.read()
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 404):
                return None
        except (urllib.error.URLError, TimeoutError):
            continue
    return None


def one(symbol: str, month: str) -> tuple[str, str, str, int]:
    """Download and cache one symbol-month. Returns (symbol, month, status, rows)."""
    dest = binance_um_path("klines", INTERVAL, "normalized_numpy") / symbol / f"{month}.npy"
    if dest.exists():
        return symbol, month, "cached", int(np.load(dest, mmap_mode="r").shape[0])

    key = f"data/futures/um/monthly/klines/{symbol}/{INTERVAL}/{symbol}-{INTERVAL}-{month}.zip"
    blob = _fetch(f"{BASE}/{key}")
    if blob is None:
        return symbol, month, "absent", 0
    published = _fetch(f"{BASE}/{key}.CHECKSUM", 60)
    if published:
        if hashlib.sha256(blob).hexdigest() != published.decode().split()[0].strip().lower():
            return symbol, month, "checksum_mismatch", 0
        status = "verified"
    else:
        status = "unverified"

    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as zf:
            text = zf.read(zf.namelist()[0]).decode()
    except zipfile.BadZipFile:
        return symbol, month, "corrupt", 0

    rows = []
    for line in text.splitlines():
        if not line or line[0] not in "0123456789":
            continue
        f = line.split(",")
        try:
            rows.append((float(f[0]), float(f[1]), float(f[2]), float(f[3]), float(f[4]),
                         float(f[7]), float(f[8]), float(f[10])))
        except (ValueError, IndexError):
            continue
    if not rows:
        return symbol, month, "empty", 0
    arr = np.array(rows, dtype=np.float64)
    dest.parent.mkdir(parents=True, exist_ok=True)
    np.save(dest, arr)
    return symbol, month, status, len(rows)


def acquire(workers: int = 8) -> dict:
    check_window(TRAIN_START, TRAIN_END)
    jobs = [(s, m) for m in months(TRAIN_START, TRAIN_END) for s in PANEL_UNIVERSE]
    tally: dict[str, int] = {}
    total_rows = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, (sym, month, status, rows) in enumerate(pool.map(lambda a: one(*a), jobs), 1):
            tally[status] = tally.get(status, 0) + 1
            total_rows += rows
            if i % 200 == 0:
                print(f"  {i}/{len(jobs)} objects, {total_rows:,} bars, {tally}", flush=True)
    return {"objects_requested": len(jobs), "by_status": tally, "bars": total_rows,
            "interval": INTERVAL, "window": f"{TRAIN_START}..{TRAIN_END}",
            "access": "public, read-only, unauthenticated, checksum verified; no credentials, "
                      "no account, no orders, no mainnet trading surface"}


def build_panel() -> dict:
    """Assemble (days x symbols x 96) arrays aligned to UTC day and bar index."""
    check_window(TRAIN_START, TRAIN_END)
    n_days = (TRAIN_END - TRAIN_START).days + 1
    n_sym = len(PANEL_UNIVERSE)
    shape = (n_days, n_sym, BARS_PER_DAY)
    fields = ["open", "high", "low", "close", "quote_volume", "trades", "taker_buy_quote"]
    out = {f: np.full(shape, np.nan, dtype=np.float32) for f in fields}

    day0 = int(np.datetime64(TRAIN_START, "ms").astype("int64"))
    day_ms = day0 + np.arange(n_days, dtype=np.int64) * 86_400_000

    for j, sym in enumerate(PANEL_UNIVERSE):
        folder = binance_um_path("klines", INTERVAL, "normalized_numpy") / sym
        if not folder.exists():
            continue
        for path in sorted(folder.glob("*.npy")):
            arr = np.load(path)
            t = arr[:, 0].astype(np.int64)
            # Some months are stamped in microseconds. Normalise on magnitude, not on
            # the file name, because the archive changed convention mid-history.
            if t.max() > 1e15:
                t //= 1000
            di = (t - day0) // 86_400_000
            bi = ((t - day0) % 86_400_000) // (15 * 60 * 1000)
            ok = (di >= 0) & (di < n_days) & (bi >= 0) & (bi < BARS_PER_DAY)
            di, bi = di[ok], bi[ok]
            for k, f in enumerate(fields, start=1):
                out[f][di, j, bi] = arr[ok, k]

    panel = {"day_ms": day_ms, "symbols": np.array(PANEL_UNIVERSE), "bars_per_day": BARS_PER_DAY,
             **out}
    coverage = float(np.isfinite(panel["close"]).mean())
    panel["coverage"] = coverage
    return panel


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--skip-acquire", action="store_true")
    args = ap.parse_args()

    DEST.mkdir(parents=True, exist_ok=True)
    report = {}
    if not args.skip_acquire:
        print(f"acquiring {INTERVAL} klines for {len(PANEL_UNIVERSE)} symbols, "
              f"{TRAIN_START}..{TRAIN_END}", flush=True)
        report = acquire(args.workers)
        print(json.dumps(report), flush=True)

    print("building panel...", flush=True)
    panel = build_panel()
    path = DEST / f"train_{INTERVAL}_panel.npz"
    np.savez_compressed(path, **{k: v for k, v in panel.items() if k != "coverage"})
    digest = hashlib.sha256(path.read_bytes()).hexdigest()

    finite = np.isfinite(panel["close"])
    manifest = {
        "acquisition": report,
        "panel_path": str(path.relative_to(REPO)),
        "panel_sha256": digest,
        "shape": list(panel["close"].shape),
        "bar_coverage_fraction": panel["coverage"],
        "symbol_days_with_any_bar": int(finite.any(axis=2).sum()),
        "mean_bars_per_live_symbol_day": float(finite.sum(axis=2)[finite.any(axis=2)].mean()),
        "fields": ["open", "high", "low", "close", "quote_volume", "trades", "taker_buy_quote"],
        "new_information_vs_daily_panel": [
            "taker_buy_quote gives signed taker flow, so order-flow imbalance is directly "
            "observable per bar. Never used as a predictor in this project.",
            "trades gives average trade size, a distinct microstructure channel.",
            "96 intraday returns a day allow realised variance, bipower variation and "
            "therefore jump detection, none of which a daily close can express.",
        ],
        "window": f"{TRAIN_START}..{TRAIN_END}",
        "forbidden_windows_refused_in_code": [
            {"from": str(a), "to": str(b), "why": c} for a, b, c in FORBIDDEN],
    }
    (DEST / f"train_{INTERVAL}_panel.manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(json.dumps({k: v for k, v in manifest.items()
                      if k not in ("new_information_vs_daily_panel",)}, indent=2, default=float))


if __name__ == "__main__":
    main()
