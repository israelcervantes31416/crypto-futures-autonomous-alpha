"""Is the 018-022 family's one-year dependence in the signal or in the risk layer?

Lineage-021 and Lineage-022 both earn ~53% of their PnL in 2023, and breadth did
not move it. Before proposing any successor, measure whether the raw predictive
content of seven-day cross-sectional momentum is itself concentrated in 2023, or
whether the concentration is introduced downstream by sizing, the volatility
overlay and costs.

This is a measurement, not a candidate. Nothing here is fitted, selected or
promoted; the only decision it informs is whether to close the family.

Forward returns are used deliberately -- this scores signal quality, not a
tradable rule. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import (
    ANNUALIZATION_DAYS,
    HOLD_DAYS,
    LEGS_PER_SIDE,
    LOOKBACK_DAYS,
    MINIMUM_ELIGIBLE_SYMBOLS,
    RISK_THRESHOLD_ANNUAL_VOL,
    load_panel,
    market_volatility_series,
)


def rank(a: np.ndarray) -> np.ndarray:
    order = np.argsort(a, kind="stable")
    out = np.empty(len(a), dtype=float)
    out[order] = np.arange(len(a), dtype=float)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    panel = load_panel()
    close = panel["close"]
    member = panel["membership"]
    n_days = close.shape[0]
    vol = market_volatility_series(panel)

    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    years = dates.astype("datetime64[Y]").astype(int) + 1970

    rows = []
    for t in range(LOOKBACK_DAYS + 1, n_days - HOLD_DAYS):
        mom = close[t - 1] / close[t - 1 - LOOKBACK_DAYS] - 1.0
        fwd = close[t - 1 + HOLD_DAYS] / close[t - 1] - 1.0
        ok = member[t] & np.isfinite(mom) & np.isfinite(fwd)
        n = int(ok.sum())
        if n < MINIMUM_ELIGIBLE_SYMBOLS:
            continue
        m, f = mom[ok], fwd[ok]
        rm, rf = rank(m), rank(f)
        sm, sf = rm.std(), rf.std()
        ic = float(((rm - rm.mean()) * (rf - rf.mean())).mean() / (sm * sf)) if sm > 0 and sf > 0 else 0.0

        # IC over the whole cross-section can be ~0 while the extremes still pay,
        # and the extremes are exactly what Lineage-021 trades. Measure the bet
        # it actually places: equal-weight top-k long minus bottom-k short.
        order = np.argsort(m, kind="stable")
        tail = float(f[order[-LEGS_PER_SIDE:]].mean() - f[order[:LEGS_PER_SIDE]].mean())

        rows.append(
            {
                "year": int(years[t]),
                "ic": ic,
                "tail_spread": tail,
                "dispersion": float(np.std(m, ddof=1)),
                "breadth": n,
                "risk_off": bool(np.isfinite(vol[t]) and vol[t] > RISK_THRESHOLD_ANNUAL_VOL),
                "market_vol": float(vol[t]) if np.isfinite(vol[t]) else float("nan"),
            }
        )

    def block(sel, label):
        ics = np.array([r["ic"] for r in sel])
        tails = np.array([r["tail_spread"] for r in sel])
        disp = np.array([r["dispersion"] for r in sel])
        br = np.array([r["breadth"] for r in sel])

        def deflated_t(x):
            # Overlapping 14-day forward windows: effective n is days / HOLD_DAYS.
            if len(x) < 2 or x.std(ddof=1) == 0:
                return 0.0
            return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x) / HOLD_DAYS)))

        return {
            "label": label,
            "days": len(ics),
            "mean_ic": float(ics.mean()),
            "t_stat": deflated_t(ics),
            "share_positive_ic": float((ics > 0).mean()),
            "mean_tail_spread": float(tails.mean()),
            "tail_t_stat": deflated_t(tails),
            "share_positive_tail": float((tails > 0).mean()),
            "mean_dispersion": float(disp.mean()),
            "mean_breadth": float(br.mean()),
        }

    by_year = [block([r for r in rows if r["year"] == y], str(y)) for y in sorted({r["year"] for r in rows})]
    overall = block(rows, "2020-2024")
    ex_2023 = block([r for r in rows if r["year"] != 2023], "ex-2023")
    risk_on = block([r for r in rows if not r["risk_off"]], "risk-on days")
    risk_off = block([r for r in rows if r["risk_off"]], "risk-off days")

    print(
        f"{'period':14s} {'days':>6s} {'mean IC':>9s} {'t':>6s} {'IC>0':>7s} "
        f"{'tail bp':>9s} {'t':>6s} {'tail>0':>7s} {'disp':>7s}"
    )
    for b in by_year + [overall, ex_2023, risk_on, risk_off]:
        if b["label"] == "2020-2024":
            print("-" * 78)
        print(
            f"{b['label']:14s} {b['days']:6d} {b['mean_ic']:9.4f} {b['t_stat']:6.2f} "
            f"{b['share_positive_ic']*100:6.1f}% {b['mean_tail_spread']*1e4:9.1f} "
            f"{b['tail_t_stat']:6.2f} {b['share_positive_tail']*100:6.1f}% {b['mean_dispersion']:7.4f}"
        )

    payload = {
        "note": "signal-quality measurement on TRAIN; nothing fitted, selected or promoted",
        "hold_days": HOLD_DAYS,
        "lookback_days": LOOKBACK_DAYS,
        "annualization_days": ANNUALIZATION_DAYS,
        "by_year": by_year,
        "overall": overall,
        "ex_2023": ex_2023,
        "risk_on": risk_on,
        "risk_off": risk_off,
    }
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
