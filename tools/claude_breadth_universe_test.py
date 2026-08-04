"""Does breadth from NEW symbols raise the information ratio?

Lineage-022 tested breadth by reweighting the same forty names and failed: it
diluted a tail bet with an uninformative middle. This is a different question.
The archive carries 832 USDT perpetuals and the live count runs from 81 to 396
across the study window, while the panel used at most 20 point-in-time names. Under
the fundamental law breadth enters as a square root, so widening the point-in-time
universe from 20 to 150 should move the information ratio by about 2.7 if the
information coefficient survives -- and unlike reweighting, adding names at
constant selectivity makes the tails *more* extreme.

Universe construction is causal: rank by trailing 20-day median dollar volume and
take the top N. Two leg policies are run, because they test different things.
Constant selectivity keeps the tails at the same percentile and adds positions,
which is the fundamental-law prediction. Fixed legs keeps four per side and makes
the tails more extreme as N grows, which tests whether the edge concentrates.

Walk-forward is built in rather than bolted on: everything is reported on
2020-2022 and 2023-2024 separately, because this project has now twice found that
full-sample rankings do not transfer.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

ANNUALIZATION_DAYS = 365.25
COST_BPS_PER_SIDE = 5.5 + 1.0 + 1.5
HOLD = 5
LOOKBACK = 14
SIZING_WINDOW = 20
SPLIT_DATE = np.datetime64("2023-01-01")
UNIVERSE_SIZES = [20, 40, 60, 100, 150, 250]
SELECTIVITY = 0.20  # four legs per side out of twenty


def sharpe(x: np.ndarray) -> float:
    sd = x.std(ddof=1)
    return float(x.mean() / sd * np.sqrt(ANNUALIZATION_DAYS)) if sd > 0 and len(x) > 1 else 0.0


def run_universe(close: np.ndarray, dvol: np.ndarray, n_universe: int,
                 fixed_legs: int | None) -> dict:
    n_days, n_sym = close.shape
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = np.nan_to_num(close[1:] / close[:-1] - 1.0, nan=0.0)

    # Causal liquidity screen: trailing median dollar volume through t-1.
    liq = np.full_like(dvol, np.nan)
    for t in range(SIZING_WINDOW, n_days):
        with np.errstate(invalid="ignore"):
            liq[t] = np.nanmedian(dvol[t - SIZING_WINDOW:t], axis=0)

    b = np.zeros((n_days, n_sym))
    legs_used = []
    for t in range(LOOKBACK + 1, n_days):
        with np.errstate(invalid="ignore", divide="ignore"):
            sig = close[t - 1] / close[t - 1 - LOOKBACK] - 1.0
        ok = np.isfinite(sig) & np.isfinite(close[t]) & np.isfinite(liq[t]) & (liq[t] > 0)
        idx = np.nonzero(ok)[0]
        if idx.size < 8:
            continue
        # Point-in-time universe: the N most liquid eligible names.
        take = idx[np.argsort(liq[t][idx])[::-1][:n_universe]]
        legs = fixed_legs if fixed_legs else max(1, int(round(len(take) * SELECTIVITY / 2)))
        if len(take) < 2 * legs:
            continue
        order = take[np.argsort(sig[take], kind="stable")]
        b[t, order[-legs:]] = 0.5 / legs
        b[t, order[:legs]] = -0.5 / legs
        legs_used.append(legs)

    csum = np.cumsum(np.vstack([np.zeros((1, n_sym)), b]), axis=0)
    w = np.zeros((n_days, n_sym))
    w[HOLD:] = (csum[HOLD:-1] - csum[:-HOLD - 1]) / HOLD
    gross = np.nansum(w[:-1] * ret, axis=1)
    turn = np.abs(np.diff(w, axis=0, prepend=np.zeros((1, n_sym)))).sum(axis=1)
    pnl = gross - (turn * COST_BPS_PER_SIDE / 1e4)[:-1]
    return {"pnl": pnl, "mean_legs": float(np.mean(legs_used)) if legs_used else 0.0,
            "turnover": float(turn.sum())}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    z = np.load(args.panel, allow_pickle=True)
    close = z["close"]
    dvol = z["quote_volume"]
    days = z["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    split = int(np.searchsorted(days, SPLIT_DATE))
    listed = np.isfinite(close)
    print(f"panel {close.shape[0]} days x {close.shape[1]} symbols; "
          f"mean live per day {listed.sum(1).mean():.1f}, max {listed.sum(1).max()}")
    print(f"split at {days[split]}\n")

    rows = []
    for policy, fixed in (("constant selectivity", None), ("fixed 4 legs", 4)):
        print(f"--- {policy} ---")
        print(f"{'universe':>9s} {'legs':>6s} {'full Sh':>8s} {'ann %':>8s} "
              f"{'2020-22':>9s} {'2023-24':>9s} {'turnover':>9s}")
        for n_universe in UNIVERSE_SIZES:
            r = run_universe(close, dvol, n_universe, fixed)
            pnl = r["pnl"]
            row = {"policy": policy, "universe": n_universe, "mean_legs": r["mean_legs"],
                   "sharpe_full": sharpe(pnl),
                   "annualized": float(pnl.mean() * ANNUALIZATION_DAYS),
                   "sharpe_2020_22": sharpe(pnl[:split - 1]),
                   "sharpe_2023_24": sharpe(pnl[split - 1:]),
                   "turnover": r["turnover"]}
            rows.append(row)
            print(f"{n_universe:9d} {r['mean_legs']:6.1f} {row['sharpe_full']:8.3f} "
                  f"{row['annualized']*100:7.2f}% {row['sharpe_2020_22']:9.3f} "
                  f"{row['sharpe_2023_24']:9.3f} {r['turnover']:9.0f}")
        print()

    base = next(r for r in rows if r["policy"] == "constant selectivity" and r["universe"] == 20)
    print("fundamental-law check, constant selectivity: Sharpe should scale with sqrt(N/20)")
    print(f"{'universe':>9s} {'predicted':>10s} {'observed':>9s} {'ratio':>7s}")
    for r in rows:
        if r["policy"] != "constant selectivity":
            continue
        pred = base["sharpe_full"] * np.sqrt(r["universe"] / 20)
        got = r["sharpe_full"]
        print(f"{r['universe']:9d} {pred:10.3f} {got:9.3f} {got/pred if pred else 0:7.2f}")

    if args.out:
        Path(args.out).write_text(json.dumps({
            "hold": HOLD, "lookback": LOOKBACK, "selectivity": SELECTIVITY,
            "cost_bps_per_side": COST_BPS_PER_SIDE, "split": str(SPLIT_DATE),
            "rows": rows}, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
