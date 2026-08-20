"""Check the assumed cost and liquidity model against real order books.

Every economic figure this project has produced assumes a 1 bp baseline half-spread
(2 bp adverse) and treats "0.25% of the trailing 20-window 10th-percentile execution
quote volume" as a stand-in for available liquidity. Neither has ever met a real
quote or a real book, and the traded universe runs from BTCUSDT to WAVESUSDT.

bookDepth gives resting notional in bands around mid, sampled roughly every 43
seconds. That answers the liquidity question directly: how large is the position the
engine wants, against what is actually resting within 1% of mid, in the exact
00:30-04:15 UTC window where the engine trades.

Reports the ratio of intended position to real depth, per symbol, so the sizing rule
can be judged conservative or optimistic on evidence rather than assumption.
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from alpha_engine.shared_data import binance_um_path  # noqa: E402


def depth_dir() -> Path:
    return binance_um_path("bookDepth", "daily", "vendor_zip")

# Engine sizing: capital * gross / (hold * legs_per_side * 2).
GROSS, HOLD, LEGS = 0.5, 5, 4
EXEC_START_MIN = 30          # 00:30 UTC
EXEC_END_MIN = 4 * 60 + 15   # 04:15 UTC


def load_symbol(symbol: str) -> dict[int, list[float]]:
    """Notional resting within each percentage band, restricted to the execution window."""
    out: dict[int, list[float]] = defaultdict(list)
    folder = depth_dir() / symbol
    if not folder.exists():
        return out
    for zf in sorted(folder.glob("*.zip")):
        with zipfile.ZipFile(zf) as z:
            for line in z.read(z.namelist()[0]).decode().splitlines():
                parts = line.split(",")
                if len(parts) != 4 or parts[1] == "percentage":
                    continue
                ts = parts[0]
                try:
                    minute = int(ts[11:13]) * 60 + int(ts[14:16])
                except (ValueError, IndexError):
                    continue
                if not (EXEC_START_MIN <= minute <= EXEC_END_MIN):
                    continue
                try:
                    out[int(parts[1])].append(float(parts[3]))
                except ValueError:
                    continue
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--capital", type=float, nargs="+", default=[100_000.0, 1_000_000.0])
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    root = depth_dir()
    symbols = sorted(p.name for p in root.iterdir() if p.is_dir()) if root.exists() else []
    if not symbols:
        raise SystemExit("no bookDepth data; run claude_microstructure_acquire.py first")

    print(f"resting notional within 1% of mid, 00:30-04:15 UTC, {len(symbols)} symbols")
    print(f"{'symbol':11s} {'snaps':>7s} {'p05 $':>12s} {'median $':>12s} {'p95 $':>12s} "
          f"{'leg@100k':>10s} {'%depth':>8s} {'leg@1m':>9s} {'%depth':>8s}")

    rows = []
    for sym in symbols:
        bands = load_symbol(sym)
        one_pct = np.array(bands.get(1, []) + bands.get(-1, []))
        if one_pct.size == 0:
            print(f"{sym:11s} no usable snapshots in the execution window")
            continue
        p05, med, p95 = np.percentile(one_pct, [5, 50, 95])
        row = {"symbol": sym, "snapshots": int(one_pct.size),
               "depth_1pct_p05": float(p05), "depth_1pct_median": float(med),
               "depth_1pct_p95": float(p95)}
        cells = ""
        for cap in args.capital:
            leg = cap * GROSS / (HOLD * LEGS * 2)
            share = leg / p05           # against the thin tail, not the median
            row[f"leg_notional_{int(cap)}"] = leg
            row[f"share_of_p05_depth_{int(cap)}"] = float(share)
            cells += f" {leg:9,.0f} {share*100:7.2f}%"
        rows.append(row)
        print(f"{sym:11s} {one_pct.size:7d} {p05:12,.0f} {med:12,.0f} {p95:12,.0f}{cells}")

    worst = max(rows, key=lambda r: r["share_of_p05_depth_1000000"])
    print(f"\nthinnest book relative to intended size: {worst['symbol']}")
    print(f"  at $1m the leg is {worst['share_of_p05_depth_1000000']*100:.2f}% of the "
          f"5th-percentile depth within 1% of mid")
    over = [r for r in rows if r["share_of_p05_depth_1000000"] > 0.10]
    print(f"  symbols where the $1m leg exceeds 10% of that depth: "
          f"{len(over)} of {len(rows)}" + (f" ({', '.join(r['symbol'] for r in over)})" if over else ""))

    print("\nA leg that is a small fraction of resting depth in the thin tail means the")
    print("sizing rule is conservative. A large fraction means the capacity claims rest")
    print("on a volume proxy that real books do not support.")

    if args.out:
        Path(args.out).write_text(json.dumps(
            {"execution_window_utc": "00:30-04:15", "band": "1% of mid",
             "gross": GROSS, "hold": HOLD, "legs_per_side": LEGS,
             "rows": rows}, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
