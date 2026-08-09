"""Acquire 15-minute data for a point-in-time liquidity stratum below the majors.

Lineage-043 measured that the binding constraint on clause F3 of the economic floor is the
POSITIVE COUNT, not the estimator. This buys positives the only honest way: more symbols.

The selection rule is the part that can go wrong, so it is the part stated most precisely.
Monthly, using only data strictly before the month start, symbols are ranked by TRAILING
30-day median daily quote volume and ranks 21 to 60 are taken. Volume only. Never a return,
never a Sharpe, never an outcome.

Two properties are load-bearing and both are the opposite of what this project did the last
time it extended a panel:

  NO SURVIVAL FILTER   there is no minimum-live-days requirement and no requirement to be
                       alive at the end of the window. The earlier 80-symbol extension required
                       900 live days, which is a survival filter, and its listing-date bias is
                       already recorded in DATA_CATALOG. A name that was liquid in 2021 and
                       delisted in 2022 belongs here with its real termination.
  MEMBERSHIP IS STORED point-in-time stratum membership is written into the panel as a
                       (day x symbol) boolean array, so the experiment consumes it rather than
                       re-deriving it later and drifting.

Public, read-only, unauthenticated, checksum verified. No credentials, no account, no orders,
no mainnet. DEVELOPMENT window only; the consumed 2025 split and the 2026H1 seal are refused in
code below, not by convention.

Contract: artifacts/freezes/m09_lineage_044_thin_stratum_cascade_development_contract.json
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

DAILY = REPO / "data" / "derived" / "universe" / "usdm_daily_full_universe.npz"
PANEL = REPO / "data" / "derived" / "intraday" / "train_15m_thin_stratum.npz"
MANIFEST = REPO / "artifacts" / "results" / "m09_thin_stratum_acquisition_manifest.json"
CONTRACT = (REPO / "artifacts" / "freezes"
            / "m09_lineage_044_thin_stratum_cascade_development_contract.json")

BASE = "https://data.binance.vision"
INTERVAL = "15m"
BARS_PER_DAY = 96


def raw_root() -> Path:
    return binance_um_path("klines", INTERVAL, "vendor_zip")

WINDOW_FIRST = date(2020, 1, 1)
WINDOW_LAST_EXCLUSIVE = date(2025, 1, 1)
FORBIDDEN_FROM = date(2025, 1, 1)          # consumed SELECTION and the 2026H1 seal live beyond

MIN_LISTING_AGE_DAYS = 90
RECENT_PRINT_DAYS = 5
LIQUIDITY_WINDOW_DAYS = 30
MIN_MEDIAN_DAILY_QUOTE = 5_000_000.0
STRATUM_FIRST_RANK = 21
STRATUM_LAST_RANK = 60

ALREADY_HELD = [
    "AAVEUSDT", "ADAUSDT", "ALGOUSDT", "ATOMUSDT", "AVAXUSDT", "BCHUSDT", "BNBUSDT",
    "BTCUSDT", "COMPUSDT", "CRVUSDT", "DOGEUSDT", "DOTUSDT", "EGLDUSDT", "EOSUSDT",
    "ETCUSDT", "ETHUSDT", "FILUSDT", "FTMUSDT", "IOTAUSDT", "KAVAUSDT", "LINKUSDT",
    "LTCUSDT", "LUNAUSDT", "MKRUSDT", "NEARUSDT", "RUNEUSDT", "SNXUSDT", "SOLUSDT",
    "SRMUSDT", "SUSHIUSDT", "THETAUSDT", "TRBUSDT", "TRXUSDT", "UNIUSDT", "WAVESUSDT",
    "XEMUSDT", "XLMUSDT", "XRPUSDT", "YFIUSDT", "ZECUSDT",
]


def guard(day: date) -> None:
    """Refuse the consumed split and the seal in code. Convention is not a guard."""
    if day >= FORBIDDEN_FROM:
        raise SystemExit(f"REFUSED: {day} is at or beyond {FORBIDDEN_FROM}; the 2025 split is "
                         "consumed and 2026H1 is sealed")


# ------------------------------------------------------------------ point-in-time selection

def select_stratum() -> dict:
    """The declared monthly rule. Trailing volume only; nothing here can see an outcome."""
    with np.load(DAILY, allow_pickle=True) as source:
        symbols = [str(s) for s in source["symbols"]]
        qv = source["quote_volume"]
        close = source["close"]
        day_ms = source["day_ms"].astype(np.int64)
    dates = day_ms.astype("datetime64[ms]").astype("datetime64[D]")
    guard(date.fromisoformat(str(dates[-1])))
    n_days, n_sym = qv.shape

    printed = np.isfinite(close) & np.isfinite(qv) & (qv > 0)
    first_print = np.array([int(np.argmax(printed[:, j])) if printed[:, j].any() else -1
                            for j in range(n_sym)])
    last_print = np.array([n_days - 1 - int(np.argmax(printed[::-1, j]))
                           if printed[:, j].any() else -1 for j in range(n_sym)])

    month_of_day = np.array([str(d)[:7] for d in dates])
    months = sorted(set(month_of_day.tolist()))
    membership = np.zeros((n_days, n_sym), dtype=bool)
    per_month = []
    union: set[str] = set()

    for month in months:
        rows = np.flatnonzero(month_of_day == month)
        t = int(rows[0])
        if t < max(MIN_LISTING_AGE_DAYS, LIQUIDITY_WINDOW_DAYS):
            continue
        age_ok = (first_print >= 0) & (first_print <= t - MIN_LISTING_AGE_DAYS)
        recent = printed[t - RECENT_PRINT_DAYS:t].any(axis=0)
        window = qv[t - LIQUIDITY_WINDOW_DAYS:t]
        median = np.nanmedian(np.where(np.isfinite(window), window, np.nan), axis=0)
        eligible = age_ok & recent & np.isfinite(median) & (median >= MIN_MEDIAN_DAILY_QUOTE)
        idx = np.flatnonzero(eligible)
        if idx.size == 0:
            continue
        ranked = idx[np.argsort(median[idx], kind="stable")[::-1]]
        stratum = ranked[STRATUM_FIRST_RANK - 1:STRATUM_LAST_RANK]
        membership[np.ix_(rows, stratum)] = True
        per_month.append({"month": month, "eligible": int(idx.size),
                          "stratum": int(stratum.size)})
        union.update(symbols[j] for j in stratum)

    held = set(ALREADY_HELD)
    to_acquire = sorted(union - held)
    terminated = [s for s in to_acquire if last_print[symbols.index(s)] < n_days - RECENT_PRINT_DAYS]
    return {
        "symbols_all": symbols, "membership": membership, "day_ms": day_ms,
        "union": sorted(union), "to_acquire": to_acquire,
        "overlap_with_held": sorted(union & held),
        "terminated_inside_window": terminated,
        "per_month": per_month,
        "first_print_index": {symbols[j]: int(first_print[j]) for j in range(n_sym)
                              if first_print[j] >= 0},
    }


# ------------------------------------------------------------------------------ acquisition

def _fetch(url: str, timeout: int = 120) -> bytes | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.read()
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError):
        return None


def months_in_window() -> list[str]:
    out, year, month = [], WINDOW_FIRST.year, WINDOW_FIRST.month
    while (year, month) < (WINDOW_LAST_EXCLUSIVE.year, WINDOW_LAST_EXCLUSIVE.month):
        out.append(f"{year:04d}-{month:02d}")
        month += 1
        if month == 13:
            year, month = year + 1, 1
    return out


def one(symbol: str, month: str) -> dict:
    """Download and checksum-verify one monthly object. A mismatch discards, never imputes."""
    guard(date(int(month[:4]), int(month[5:7]), 1))
    target = raw_root() / symbol / f"{symbol}-{INTERVAL}-{month}.zip"
    if target.exists():
        return {"symbol": symbol, "month": month, "status": "cached",
                "bytes": target.stat().st_size}
    key = f"data/futures/um/monthly/klines/{symbol}/{INTERVAL}/{symbol}-{INTERVAL}-{month}.zip"
    blob = _fetch(f"{BASE}/{key}")
    if blob is None:
        return {"symbol": symbol, "month": month, "status": "absent", "bytes": 0}
    published = _fetch(f"{BASE}/{key}.CHECKSUM", 60)
    if published is None:
        return {"symbol": symbol, "month": month, "status": "no_checksum", "bytes": 0}
    if hashlib.sha256(blob).hexdigest() != published.decode().split()[0].strip().lower():
        return {"symbol": symbol, "month": month, "status": "checksum_mismatch", "bytes": 0}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(blob)
    return {"symbol": symbol, "month": month, "status": "verified", "bytes": len(blob)}


def acquire(symbols: list[str], workers: int = 8) -> list[dict]:
    jobs = [(s, m) for s in symbols for m in months_in_window()]
    print(f"{len(symbols)} symbols x {len(months_in_window())} months = {len(jobs):,} probes")
    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, row in enumerate(pool.map(lambda a: one(*a), jobs), start=1):
            results.append(row)
            if i % 500 == 0:
                verified = sum(1 for r in results if r["status"] in ("verified", "cached"))
                print(f"  {i:,}/{len(jobs):,}  verified/cached {verified:,}  "
                      f"{sum(r['bytes'] for r in results) / 1e9:.2f} GB", flush=True)
    return results


# ---------------------------------------------------------------------------- panel build

def read_symbol(symbol: str) -> dict[int, tuple[float, ...]]:
    """open, high, low, close, quote_volume, trades, taker_buy_quote keyed by open time."""
    bars: dict[int, tuple[float, ...]] = {}
    source = raw_root() / symbol
    for path in sorted(source.glob("*.zip")) if source.exists() else []:
        try:
            with zipfile.ZipFile(path) as archive:
                name = archive.namelist()[0]
                with archive.open(name) as handle:
                    for line in io.TextIOWrapper(handle, encoding="utf-8"):
                        parts = line.rstrip("\n").split(",")
                        if not parts or not parts[0] or parts[0][0] not in "0123456789":
                            continue
                        try:
                            stamp = int(float(parts[0]))
                            bars[stamp] = (float(parts[1]), float(parts[2]), float(parts[3]),
                                           float(parts[4]), float(parts[7]), float(parts[8]),
                                           float(parts[10]))
                        except (ValueError, IndexError):
                            continue
        except zipfile.BadZipFile:
            continue
    return bars


def build_panel(selection: dict, symbols: list[str]) -> dict:
    day_ms = selection["day_ms"]
    n_days = day_ms.size
    n_sym = len(symbols)
    shape = (n_days, n_sym, BARS_PER_DAY)
    fields = {name: np.full(shape, np.nan, dtype=np.float32) for name in
              ("open", "high", "low", "close", "quote_volume", "trades", "taker_buy_quote")}
    offsets = np.arange(BARS_PER_DAY, dtype=np.int64) * 900_000
    coverage = {}
    for j, symbol in enumerate(symbols):
        bars = read_symbol(symbol)
        if not bars:
            coverage[symbol] = 0.0
            continue
        filled = 0
        for i in range(n_days):
            base = int(day_ms[i])
            for b in range(BARS_PER_DAY):
                row = bars.get(base + int(offsets[b]))
                if row is None:
                    continue
                (fields["open"][i, j, b], fields["high"][i, j, b], fields["low"][i, j, b],
                 fields["close"][i, j, b], fields["quote_volume"][i, j, b],
                 fields["trades"][i, j, b], fields["taker_buy_quote"][i, j, b]) = row
                filled += 1
        coverage[symbol] = filled / (n_days * BARS_PER_DAY)
        if (j + 1) % 20 == 0:
            print(f"  built {j + 1}/{n_sym} symbols", flush=True)
    all_symbols = selection["symbols_all"]
    columns = [all_symbols.index(s) for s in symbols]
    membership = selection["membership"][:, columns]
    return {"day_ms": day_ms, "symbols": np.array(symbols),
            "bars_per_day": np.int64(BARS_PER_DAY),
            "stratum_membership": membership, **fields, "_coverage": coverage}


def main() -> None:
    if not CONTRACT.exists():
        raise SystemExit("the L044 contract must exist and be committed before acquiring data")
    parser = argparse.ArgumentParser()
    parser.add_argument("--select-only", action="store_true",
                        help="print the point-in-time selection and exit without downloading")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--build-only", action="store_true",
                        help="skip download, build the panel from what is already cached")
    args = parser.parse_args()

    selection = select_stratum()
    print(f"point-in-time stratum ranks {STRATUM_FIRST_RANK}-{STRATUM_LAST_RANK}, "
          f"monthly, trailing volume only")
    print(f"  union over months: {len(selection['union'])} symbols "
          f"({len(selection['overlap_with_held'])} already held, "
          f"{len(selection['to_acquire'])} to acquire)")
    print(f"  of those to acquire, {len(selection['terminated_inside_window'])} TERMINATE inside "
          f"the window and are kept: "
          f"{', '.join(selection['terminated_inside_window'][:12])}"
          f"{' ...' if len(selection['terminated_inside_window']) > 12 else ''}")
    eligible = [m["eligible"] for m in selection["per_month"]]
    print(f"  eligible names/month: mean {np.mean(eligible):.1f}, min {min(eligible)}, "
          f"max {max(eligible)} over {len(selection['per_month'])} months")
    if args.select_only:
        return

    results: list[dict] = []
    if not args.build_only:
        raw_root().mkdir(parents=True, exist_ok=True)
        results = acquire(selection["to_acquire"], workers=args.workers)
        status: dict[str, int] = {}
        for row in results:
            status[row["status"]] = status.get(row["status"], 0) + 1
        print(f"\nacquisition status: {status}")
        print(f"total bytes: {sum(r['bytes'] for r in results) / 1e9:.2f} GB")

    print("\nbuilding the 15-minute panel...")
    panel = build_panel(selection, selection["to_acquire"])
    coverage = panel.pop("_coverage")
    PANEL.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(PANEL, **panel)
    digest = hashlib.sha256(PANEL.read_bytes()).hexdigest()
    finite = np.isfinite(panel["close"])
    print(f"wrote {PANEL.relative_to(REPO)}  "
          f"{PANEL.stat().st_size / 1e6:.0f} MB  sha256 {digest[:16]}...")
    print(f"  shape {panel['close'].shape}, bar coverage {finite.mean():.4f}, "
          f"symbol-days with any bar {int(finite.any(axis=2).sum()):,}")
    empty = [s for s, c in coverage.items() if c == 0.0]
    print(f"  symbols with NO 15m data at all: {len(empty)}"
          f"{': ' + ', '.join(empty[:10]) if empty else ''}")

    status_counts: dict[str, int] = {}
    for row in results:
        status_counts[row["status"]] = status_counts.get(row["status"], 0) + 1
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps({
        "lineage": "M09-LINEAGE-044-THIN-STRATUM-CASCADE",
        "contract": str(CONTRACT.relative_to(REPO)).replace("\\", "/"),
        "source": f"{BASE} monthly {INTERVAL} klines, futures/um",
        "access": "public, read-only, unauthenticated, checksum verified; no credentials, no "
                  "account, no orders, no mainnet",
        "window": {"first": str(WINDOW_FIRST), "last_exclusive": str(WINDOW_LAST_EXCLUSIVE)},
        "refused_in_code_from": str(FORBIDDEN_FROM),
        "selection_rule": {
            "evaluated": "first day of each calendar month, data strictly before it only",
            "min_listing_age_days": MIN_LISTING_AGE_DAYS,
            "recent_print_days": RECENT_PRINT_DAYS,
            "liquidity_window_days": LIQUIDITY_WINDOW_DAYS,
            "min_median_daily_quote_usdt": MIN_MEDIAN_DAILY_QUOTE,
            "ranked_by": "trailing 30-day median daily quote volume, descending. Volume only.",
            "stratum_ranks": [STRATUM_FIRST_RANK, STRATUM_LAST_RANK],
            "survival_filter": "NONE. No minimum live days, no requirement to be alive at the "
                               "end of the window. This is deliberate; the earlier 80-symbol "
                               "extension required 900 live days and its listing-date bias is "
                               "recorded in DATA_CATALOG.",
        },
        "selected": {
            "union_symbols": len(selection["union"]),
            "already_held": selection["overlap_with_held"],
            "acquired": selection["to_acquire"],
            "terminated_inside_window_and_kept": selection["terminated_inside_window"],
        },
        "acquisition": {"objects_probed": len(results), "by_status": status_counts,
                        "total_bytes": sum(r["bytes"] for r in results)},
        "panel": {
            "path": str(PANEL.relative_to(REPO)).replace("\\", "/"),
            "sha256": digest, "bytes": PANEL.stat().st_size,
            "shape": list(panel["close"].shape),
            "bar_coverage_fraction": float(finite.mean()),
            "symbols_with_no_data": empty,
            "per_symbol_coverage": coverage,
            "stores_point_in_time_membership": True,
        },
        "known_limitations": [
            "same calendar window as the spent TRAIN split; new symbols are not new time",
            "thin names have more missing bars and more outages than the majors; per-symbol "
            "coverage is recorded rather than smoothed over",
            "for symbols listed before 2020-01-01 the first observed print is the panel start, "
            "so the age gate is censored from below and therefore conservative",
            "quote volume is not depth",
        ],
    }, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"wrote {MANIFEST.relative_to(REPO)}")


if __name__ == "__main__":
    main()
