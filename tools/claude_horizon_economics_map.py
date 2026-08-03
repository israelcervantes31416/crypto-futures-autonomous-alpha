"""Map the economics of cross-sectional signals across the whole horizon spectrum.

Two points of the spectrum are now measured and they contradict each other:

  15 minutes   reversal, IC t = -30.3, gross tail spread 1.92 bp against 16 bp cost
  7 / 14 days  momentum, tail spread t = 1.54, economically viable at ~7% annual

Statistical power collapses as the horizon lengthens; economic margin collapses as
it shortens. Gross edge grows with holding time while cost per round trip is
fixed, so there is a horizon where net economics peak. Twenty-three lineages all
sat at one point on this curve and nobody drew it.

This maps gross tail spread, cost, net-per-trade and NET ANNUALISED return over a
grid of lookback and holding horizons, on the causal 00:30 execution grid where
the system actually trades.

The durable finding is the SHAPE of the surface. Any single cell read off a grid
is selection-contaminated and cannot be promoted from this tool -- that would
require its own predeclared contract. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import load_panel

BASELINE_RT_BPS = 2 * (5.5 + 1.0 + 1.5)   # taker in and out
ADVERSE_RT_BPS = 2 * (6.0 + 2.0 + 3.0)
MAKER_RT_BPS = 2 * 2.0 - 2 * 1.0          # maker fee both sides, earning the half spread
LEGS = 4
DAYS_PER_YEAR = 365.25


def tail_spread(signal: np.ndarray, forward: np.ndarray, member: np.ndarray, legs: int):
    """Mean top-minus-bottom forward return per rebalance, in return units."""
    out = []
    for t in range(signal.shape[0]):
        x, y = signal[t], forward[t]
        ok = member[t] & np.isfinite(x) & np.isfinite(y)
        if ok.sum() < 2 * legs:
            continue
        xi, yi = x[ok], y[ok]
        order = np.argsort(xi, kind="stable")
        out.append(float(yi[order[-legs:]].mean() - yi[order[:legs]].mean()))
    return np.array(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    panel = load_panel()
    member = panel["membership"]
    # Trade on the 00:30 open: the price the engine actually transacts at.
    px = panel["execution_open"][:, :, 0]
    px = np.where(np.isfinite(px) & (px > 0), px, np.nan)
    n_days, n_sym = px.shape

    lookbacks = [1, 2, 3, 5, 7, 10, 14, 21, 28, 45, 60, 90]
    holds = [1, 2, 3, 5, 7, 10, 14, 21, 28, 45, 60, 90]

    print(f"gross tail spread and NET ANNUALISED return, {LEGS} legs per side, "
          f"baseline round trip {BASELINE_RT_BPS:.0f} bp")
    print("rows = lookback days, cols = hold days; each cell is net annualised %\n")
    header = "  L\\H " + "".join(f"{h:>8d}" for h in holds)
    print(header)

    grid = []
    best = None
    for L in lookbacks:
        cells = []
        line = f"{L:5d} "
        for H in holds:
            # Causal gap: the signal ends one day BEFORE the price it trades at.
            # Without this the signal and the fill share a price, and the 1.9 bp
            # 15-minute reversal measured earlier would leak in as spurious edge.
            lo, hi = L + 1, n_days - H
            with np.errstate(invalid="ignore", divide="ignore"):
                sig = px[lo - 1:hi - 1] / px[lo - 1 - L:hi - 1 - L] - 1.0
                fwd = px[lo + H:hi + H] / px[lo:hi] - 1.0
            sp = tail_spread(sig, fwd, member[lo:hi], LEGS)
            if len(sp) < 50:
                line += f"{'':>8s}"
                continue
            gross_bp = float(sp.mean() * 1e4)
            t = float(sp.mean() / (sp.std(ddof=1) / np.sqrt(len(sp) / H)))  # overlap-deflated
            net_bp = gross_bp - BASELINE_RT_BPS
            # A book holding H days rebalances 1/H of itself per day.
            net_ann = net_bp / 1e4 * (DAYS_PER_YEAR / H) * 100
            cells.append({"lookback": L, "hold": H, "gross_bp": gross_bp, "t": t,
                          "net_bp": net_bp, "net_annualized_pct": net_ann,
                          "rebalances": int(len(sp))})
            line += f"{net_ann:8.1f}"
            if best is None or net_ann > best["net_annualized_pct"]:
                best = cells[-1]
        grid.extend(cells)
        print(line)

    print("\n=== the same surface as gross bp per rebalance (cost is a flat 16 bp) ===")
    print(header)
    for L in lookbacks:
        line = f"{L:5d} "
        for H in holds:
            c = next((c for c in grid if c["lookback"] == L and c["hold"] == H), None)
            line += f"{c['gross_bp']:8.1f}" if c else f"{'':>8s}"
        print(line)

    print("\n=== overlap-deflated t of the gross spread ===")
    print(header)
    for L in lookbacks:
        line = f"{L:5d} "
        for H in holds:
            c = next((c for c in grid if c["lookback"] == L and c["hold"] == H), None)
            line += f"{c['t']:8.2f}" if c else f"{'':>8s}"
        print(line)

    pos = [c for c in grid if c["net_annualized_pct"] > 0]
    print(f"\ncells with positive net annualised return: {len(pos)} of {len(grid)}")
    if best:
        print(f"highest cell  L={best['lookback']}d H={best['hold']}d  "
              f"gross {best['gross_bp']:.1f} bp  net {best['net_annualized_pct']:.1f}% annual  "
              f"t={best['t']:.2f}")
    print("\nThe shape is the finding. A single cell read off this grid is selection")
    print("contaminated and needs its own predeclared contract before it means anything.")

    payload = {
        "legs_per_side": LEGS,
        "baseline_round_trip_bp": BASELINE_RT_BPS,
        "adverse_round_trip_bp": ADVERSE_RT_BPS,
        "maker_round_trip_bp": MAKER_RT_BPS,
        "grid": grid,
        "positive_cells": len(pos),
        "total_cells": len(grid),
        "note": "map only; the surface shape is the finding, no cell is promotable",
    }
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
