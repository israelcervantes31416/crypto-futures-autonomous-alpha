"""Rapid survey of the unexploited intraday panel.

Twenty-three lineages searched one information set: daily bars, one decision per
day, fourteen-day holds, roughly 26 independent bets per year. That set supports
Sharpe ~1.15 and the selection-adjusted arithmetic says no amount of further
searching inside it will clear the bar.

But the cache carries execution_open and execution_quote_volume shaped
(1827, 40, 16) -- sixteen 15-minute bars per symbol per day -- used so far only to
fill orders, never to predict. That is roughly a million price observations never
looked at, and fifteen intra-window decision points per day instead of one per
fourteen days.

This matters statistically rather than cosmetically: Sharpe scales with the square
root of the number of independent bets, and bets scale with frequency. A denser
information set can support a materially higher Sharpe, which is the only thing
that shortens the years-of-clean-data requirement.

Survey first, believe nothing yet. Measures whether 15-minute cross-sectional
dislocations revert, how large they are, and whether they clear costs. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import load_panel

ROUND_TRIP_BPS = {"baseline": 2 * (5.5 + 1.0 + 1.5), "adverse": 2 * (6.0 + 2.0 + 3.0)}


def rank_ic(x: np.ndarray, y: np.ndarray) -> float:
    """Spearman IC across the cross-section of one bar."""
    n = len(x)
    if n < 4:
        return np.nan
    rx = np.empty(n)
    ry = np.empty(n)
    rx[np.argsort(x, kind="stable")] = np.arange(n)
    ry[np.argsort(y, kind="stable")] = np.arange(n)
    sx, sy = rx.std(), ry.std()
    if sx == 0 or sy == 0:
        return np.nan
    return float(((rx - rx.mean()) * (ry - ry.mean())).mean() / (sx * sy))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    panel = load_panel()
    eo = panel["execution_open"]          # (days, sym, 16)
    eqv = panel["execution_quote_volume"]
    member = panel["membership"]
    n_days, n_sym, n_slice = eo.shape

    with np.errstate(invalid="ignore", divide="ignore"):
        r = eo[:, :, 1:] / eo[:, :, :-1] - 1.0   # 15 intra-window returns per day
    live = member[:, :, None] & np.isfinite(r) & (eo[:, :, :-1] > 0)
    r = np.where(live, r, np.nan)

    finite = r[np.isfinite(r)]
    print(f"intraday 15m returns: {finite.size:,} observations across "
          f"{n_days} days x {n_sym} symbols x {n_slice-1} bars")
    print(f"  mean |return|        {np.abs(finite).mean()*1e4:8.1f} bp")
    print(f"  median |return|      {np.median(np.abs(finite))*1e4:8.1f} bp")
    print(f"  stdev                {finite.std()*1e4:8.1f} bp")
    print(f"  p90 |return|         {np.percentile(np.abs(finite), 90)*1e4:8.1f} bp")
    print(f"  round trip cost      {ROUND_TRIP_BPS['baseline']:8.1f} bp baseline, "
          f"{ROUND_TRIP_BPS['adverse']:.1f} adverse")

    # Cross-sectionally demeaned returns isolate the dislocation from market moves.
    with np.errstate(invalid="ignore"):
        mkt = np.nanmean(r, axis=1, keepdims=True)
    d = r - mkt

    print("\n=== does a 15m cross-sectional dislocation revert? ===")
    print(f"{'lag':>5s} {'mean IC':>10s} {'t':>8s} {'IC>0':>8s} {'bars':>8s}")
    rows = []
    for lag in (1, 2, 3, 4, 6, 8):
        ics = []
        for day in range(n_days):
            for k in range(n_slice - 1 - lag):
                x, y = d[day, :, k], d[day, :, k + lag]
                ok = np.isfinite(x) & np.isfinite(y)
                if ok.sum() >= 8:
                    v = rank_ic(x[ok], y[ok])
                    if np.isfinite(v):
                        ics.append(v)
        ics = np.array(ics)
        t = ics.mean() / (ics.std(ddof=1) / np.sqrt(len(ics))) if len(ics) > 1 else 0.0
        rows.append({"lag": lag, "mean_ic": float(ics.mean()), "t": float(t),
                     "share_positive": float((ics > 0).mean()), "bars": int(len(ics))})
        print(f"{lag:5d} {ics.mean():10.4f} {t:8.1f} {(ics > 0).mean()*100:7.1f}% {len(ics):8d}")

    # Gross spread of a top/bottom-k dislocation portfolio, before costs.
    print("\n=== gross tail spread of a reversal book, before costs ===")
    print(f"{'legs':>5s} {'lag':>4s} {'gross bp':>10s} {'t':>8s} {'net baseline':>14s} {'net adverse':>13s}")
    tails = []
    for legs in (3, 5, 8):
        for lag in (1, 2, 4):
            sp = []
            for day in range(n_days):
                for k in range(n_slice - 1 - lag):
                    x, y = d[day, :, k], d[day, :, k + lag]
                    ok = np.isfinite(x) & np.isfinite(y)
                    if ok.sum() < 2 * legs:
                        continue
                    xi, yi = x[ok], y[ok]
                    order = np.argsort(xi, kind="stable")
                    # Reversal: long the losers, short the winners.
                    sp.append(float(yi[order[:legs]].mean() - yi[order[-legs:]].mean()))
            sp = np.array(sp)
            t = sp.mean() / (sp.std(ddof=1) / np.sqrt(len(sp))) if len(sp) > 1 else 0.0
            gross = sp.mean() * 1e4
            tails.append({"legs": legs, "lag": lag, "gross_bp": float(gross), "t": float(t),
                          "n": int(len(sp))})
            print(f"{legs:5d} {lag:4d} {gross:10.2f} {t:8.1f} "
                  f"{gross - ROUND_TRIP_BPS['baseline']:13.2f} "
                  f"{gross - ROUND_TRIP_BPS['adverse']:12.2f}")

    payload = {
        "observations": int(finite.size),
        "mean_abs_return_bp": float(np.abs(finite).mean() * 1e4),
        "stdev_bp": float(finite.std() * 1e4),
        "round_trip_cost_bp": ROUND_TRIP_BPS,
        "reversal_ic_by_lag": rows,
        "tail_spread": tails,
        "note": "survey only; nothing fitted, selected or promoted",
    }
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
