"""Run the horizon ridge through the FULL economics, not the spread approximation.

The horizon map is a tail-spread statistic with a flat 16 bp cost. It has no
liquidity bound, no 2% participation cap, no market impact, no funding, no account
netting, no fail-closed gap policy. Those are exactly the frictions that killed
Lineage-018 on capacity, so a ridge that looks good on the map means nothing until
it is replayed through the same engine that reproduced Lineage-021 to the cent.

The specific worry: the ridge trades short holds, so a vintage carries
capital*gross/hold across only `hold` overlapping vintages. At hold=2 each leg is
seven times larger than at hold=14 and turns over seven times faster. Against
that, a 14-28 day signal is far more stable than a 7-day one, so consecutive
rankings overlap and account-level netting should cancel most of the nominal
turnover. Which effect wins is an empirical question this settles.

Survey through real economics. No candidate is promoted here. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import Scenario, load_panel, run

# Read off the causal horizon map, plus the Lineage-021 corner as control.
RIDGE = [
    (7, 14), (14, 2), (14, 3), (14, 5), (14, 10), (14, 14),
    (10, 10), (10, 14), (21, 5), (21, 7), (21, 10), (28, 3), (28, 5), (28, 7),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--overlay", default="both", choices=["on", "off", "both"])
    args = ap.parse_args()

    panel = load_panel()
    modes = {"on": [True], "off": [False], "both": [True, False]}[args.overlay]

    print(f"{'L':>3s} {'H':>3s} {'ovl':>4s} {'pnl':>10s} {'ann%':>7s} {'sharpe':>7s} {'PF':>6s} "
          f"{'DD%':>6s} {'yrs':>4s} {'qtr':>6s} {'turnover$M':>11s} {'maxpart':>8s} {'cap.brk':>8s}")
    rows = []
    for lookback, hold in RIDGE:
        for ov in modes:
            r = run(panel, Scenario("BASELINE_100K"), lookback_days=lookback,
                    hold_days=hold, overlay=ov)
            r.pop("_daily_pnl"), r.pop("_symbol_daily_pnl"), r.pop("_days"), r.pop("_symbols")
            rows.append({"lookback": lookback, "hold": hold, "overlay": ov, **r})
            print(
                f"{lookback:3d} {hold:3d} {'on' if ov else 'off':>4s} {r['total_pnl']:10,.0f} "
                f"{r['annualized_return']*100:6.2f}% {r['daily_sharpe']:7.3f} "
                f"{r['daily_profit_factor']:6.3f} {r['max_drawdown_fraction']*100:5.2f}% "
                f"{r['positive_years']:2d}/{r['total_years']:1d} "
                f"{r['positive_quarters']:2d}/{r['total_quarters']:2d} "
                f"{r['gross_traded_notional']/1e6:11.1f} "
                f"{r['max_realized_participation']*100:7.2f}% {r['capacity_breaches']:8d}"
            )

    best = max(rows, key=lambda x: x["daily_sharpe"])
    print(f"\nhighest Sharpe: L={best['lookback']} H={best['hold']} overlay={best['overlay']}  "
          f"{best['total_pnl']:,.0f}  {best['annualized_return']*100:.2f}%  "
          f"Sharpe {best['daily_sharpe']:.3f}  DD {best['max_drawdown_fraction']*100:.2f}%")
    print("\nNothing here is promoted. A cell chosen off this sweep is selection")
    print("contaminated and needs its own predeclared contract and falsification set.")

    if args.out:
        Path(args.out).write_text(json.dumps({"rows": rows}, indent=2, sort_keys=True),
                                  encoding="utf-8")


if __name__ == "__main__":
    main()
