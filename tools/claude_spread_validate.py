"""Measure the real quoted spread against the assumed 1 bp / 2 bp half-spread.

The cost model behind every economic figure in this project charges a 1 bp
half-spread in the baseline scenario and 2 bp in the adverse one, uniformly across
a universe that runs from BTCUSDT to TRBUSDT. That number was assumed, never
measured. If real half-spreads on the thinner names are several basis points, the
adverse scenario is not adverse and the returns are overstated.

bookTicker carries every best bid/ask update. This measures the time-weighted
quoted half-spread inside the exact 00:30-04:15 UTC window the engine trades, per
symbol, and compares it to what the scenarios charge.

Public archive, already acquired and checksum-verified. Nothing is downloaded here.
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from alpha_engine.shared_data import binance_um_path  # noqa: E402


def ticker_dir() -> Path:
    return binance_um_path("bookTicker", "daily", "vendor_zip")
BASELINE_HALF_SPREAD_BPS = 1.0
ADVERSE_HALF_SPREAD_BPS = 2.0
EXEC_START_MS = 30 * 60 * 1000
EXEC_END_MS = (4 * 60 + 15) * 60 * 1000
DAY_MS = 86_400_000


def measure(symbol: str) -> dict | None:
    folder = ticker_dir() / symbol
    if not folder.exists():
        return None
    half_bps: list[float] = []
    weights: list[float] = []
    for zf in sorted(folder.glob("*.zip")):
        with zipfile.ZipFile(zf) as z:
            name = z.namelist()[0]
            prev_ts = None
            prev_half = None
            with z.open(name) as fh:
                header = fh.readline().decode()
                cols = [c.strip() for c in header.split(",")]
                try:
                    i_bid = cols.index("best_bid_price")
                    i_ask = cols.index("best_ask_price")
                    i_ts = cols.index("transaction_time")
                except ValueError:
                    i_bid, i_ask, i_ts = 1, 3, 5
                for raw in fh:
                    p = raw.decode().split(",")
                    try:
                        ts = int(p[i_ts])
                        bid = float(p[i_bid])
                        ask = float(p[i_ask])
                    except (ValueError, IndexError):
                        continue
                    if bid <= 0 or ask <= bid:
                        continue
                    ms = ts % DAY_MS
                    if not (EXEC_START_MS <= ms <= EXEC_END_MS):
                        prev_ts = None
                        continue
                    mid = 0.5 * (bid + ask)
                    half = (ask - bid) / 2.0 / mid * 1e4
                    if prev_ts is not None and ts > prev_ts:
                        half_bps.append(prev_half)
                        weights.append(ts - prev_ts)
                    prev_ts, prev_half = ts, half
    if not half_bps:
        return None
    h = np.array(half_bps)
    w = np.array(weights, dtype=float)
    w /= w.sum()
    order = np.argsort(h)
    hs, ws = h[order], w[order]
    cw = np.cumsum(ws)
    return {
        "symbol": symbol,
        "updates": int(h.size),
        "time_weighted_mean": float((h * w).sum()),
        "p50": float(hs[np.searchsorted(cw, 0.50)]),
        "p90": float(hs[np.searchsorted(cw, 0.90)]),
        "p99": float(hs[np.searchsorted(cw, 0.99)]),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    root = ticker_dir()
    symbols = sorted(p.name for p in root.iterdir() if p.is_dir()) if root.exists() else []
    if not symbols:
        raise SystemExit("no bookTicker data; run claude_microstructure_acquire.py first")

    print("time-weighted quoted HALF-spread in basis points, 00:30-04:15 UTC")
    print(f"{'symbol':11s} {'updates':>11s} {'mean':>8s} {'p50':>7s} {'p90':>7s} {'p99':>7s} "
          f"{'vs 1bp':>8s} {'vs 2bp':>8s}")
    rows = []
    for sym in symbols:
        r = measure(sym)
        if r is None:
            print(f"{sym:11s} no usable updates")
            continue
        r["ratio_to_baseline"] = r["time_weighted_mean"] / BASELINE_HALF_SPREAD_BPS
        r["ratio_to_adverse"] = r["time_weighted_mean"] / ADVERSE_HALF_SPREAD_BPS
        rows.append(r)
        print(f"{sym:11s} {r['updates']:11,d} {r['time_weighted_mean']:8.3f} {r['p50']:7.3f} "
              f"{r['p90']:7.3f} {r['p99']:7.3f} {r['ratio_to_baseline']:7.2f}x "
              f"{r['ratio_to_adverse']:7.2f}x")

    worst = max(rows, key=lambda r: r["time_weighted_mean"])
    over_base = [r for r in rows if r["ratio_to_baseline"] > 1.0]
    over_adv = [r for r in rows if r["ratio_to_adverse"] > 1.0]
    print(f"\nwidest measured: {worst['symbol']} at {worst['time_weighted_mean']:.3f} bp")
    print(f"symbols wider than the 1 bp baseline charge: {len(over_base)} of {len(rows)}"
          + (f" ({', '.join(r['symbol'] for r in over_base)})" if over_base else ""))
    print(f"symbols wider than the 2 bp adverse charge:  {len(over_adv)} of {len(rows)}"
          + (f" ({', '.join(r['symbol'] for r in over_adv)})" if over_adv else ""))

    if args.out:
        Path(args.out).write_text(json.dumps(
            {"window_utc": "00:30-04:15", "baseline_half_spread_bps": BASELINE_HALF_SPREAD_BPS,
             "adverse_half_spread_bps": ADVERSE_HALF_SPREAD_BPS, "rows": rows},
            indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
