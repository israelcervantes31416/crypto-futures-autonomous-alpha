"""Derive the gross fraction from the drawdown budget instead of inheriting it.

Every lineage since 018 has run at 50% gross. That number was set for a different
candidate and never re-derived. Lineage-024 draws down 7.08% against a frozen 10%
floor, so it is leaving roughly a third of its risk budget unused, and gross is
the one lever that converts unused risk budget into return without touching the
signal.

This is a risk-budget decision, not a signal fit. The rule is declared before any
number is read: take the largest gross fraction, on a coarse pre-set ladder, at
which **all twenty frozen floors still pass** across all eight scenarios,
including the $1m replays where impact bites hardest. Return is not maximised;
the risk constraint is bound.

Scaling gross is not free and the run reports the costs directly. Positions grow,
so liquidity bounds and the participation cap bite harder, impact rises
super-linearly in participation, and the $1m adverse drawdown -- already 10.21% at
50% gross -- is expected to bind before the $100k one does. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import (
    ADVERSE_COSTS,
    Scenario,
    load_panel,
    run,
)
import claude_l021_independent_replay as rep

LOOKBACK, HOLD = 14, 5
GROSS_LADDER = [0.50, 0.60, 0.70, 0.80, 1.00]  # declared before any result is read


def floors_pass(res: dict) -> tuple[bool, list[str]]:
    b = res["BASELINE_100K"]
    a = res["ADVERSE_100K"]
    z = res["ZERO_FUNDING_100K"]
    i = res["INVERTED_ZERO_COST_100K"]
    d = res["DELAYED_SIGNAL_ONE_DAY_ADVERSE_100K"]
    h = res["HALF_EXECUTION_VOLUME_BASELINE_100K"]
    m1 = res["BASELINE_1M"]
    a1 = res["ADVERSE_1M"]
    best_share = (b["total_pnl"] - b["leave_best_symbol_pnl"]) / b["total_pnl"]

    checks = {
        "baseline_annualized_return_minimum": b["annualized_return"] >= 0.05,
        "adverse_annualized_return_minimum": a["annualized_return"] >= 0.03,
        "baseline_daily_sharpe_minimum": b["daily_sharpe"] >= 0.80,
        "baseline_daily_profit_factor_minimum": b["daily_profit_factor"] >= 1.20,
        "maximum_drawdown_fraction": b["max_drawdown_fraction"] <= 0.10,
        "both_chronological_halves_positive": b["first_half_pnl"] > 0 and b["second_half_pnl"] > 0,
        "positive_years_minimum": b["positive_years"] >= 4,
        "positive_quarters_minimum": b["positive_quarters"] >= 12,
        "decision_campaigns_minimum": b["campaigns"] >= 1500,
        "leave_best_year_positive": b["leave_best_year_pnl"] > 0,
        "leave_best_symbol_positive": b["leave_best_symbol_pnl"] > 0,
        "maximum_positive_symbol_share": best_share <= 0.40,
        "zero_funding_retention_minimum": z["total_pnl"] / b["total_pnl"] >= 0.70,
        "signal_inversion_gross_negative": i["total_pnl"] < 0,
        "delayed_adverse_both_halves_positive": d["first_half_pnl"] > 0 and d["second_half_pnl"] > 0,
        "half_volume_positive_without_capacity_breach": h["total_pnl"] > 0 and h["capacity_breaches"] == 0,
        "minimum_adverse_margin_buffer": a["min_margin_buffer"] >= 10.0,
        "one_million_baseline_annualized_return_minimum": m1["annualized_return"] >= 0.05,
        "one_million_adverse_annualized_return_minimum": a1["annualized_return"] >= 0.03,
        "one_million_zero_capacity_breaches": m1["capacity_breaches"] == 0 and a1["capacity_breaches"] == 0,
    }
    return all(checks.values()), [k for k, v in checks.items() if not v]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    panel = load_panel()
    original = rep.GROSS_FRACTION_RISK_ON
    rows = []

    print(f"{'gross':>6s} {'pnl':>10s} {'ann%':>7s} {'sharpe':>7s} {'DD%':>6s} "
          f"{'adv%':>6s} {'1M%':>6s} {'1M adv%':>8s} {'1MadvDD%':>9s} {'part%':>6s} {'verdict':>9s}")
    for gross in GROSS_LADDER:
        rep.GROSS_FRACTION_RISK_ON = gross
        res = {}
        for sc in rep.SCENARIOS:
            r = run(panel, sc, lookback_days=LOOKBACK, hold_days=HOLD, causal_volume=True)
            for k in ("_daily_pnl", "_symbol_daily_pnl", "_days", "_symbols"):
                r.pop(k)
            res[sc.name] = r
        ok, failed = floors_pass(res)
        b, a1 = res["BASELINE_100K"], res["ADVERSE_1M"]
        rows.append({"gross": gross, "all_floors_pass": ok, "failed_floors": failed,
                     "results": res})
        print(
            f"{gross:6.2f} {b['total_pnl']:10,.0f} {b['annualized_return']*100:6.2f}% "
            f"{b['daily_sharpe']:7.3f} {b['max_drawdown_fraction']*100:5.2f}% "
            f"{res['ADVERSE_100K']['annualized_return']*100:5.2f}% "
            f"{res['BASELINE_1M']['annualized_return']*100:5.2f}% "
            f"{a1['annualized_return']*100:7.2f}% {a1['max_drawdown_fraction']*100:8.2f}% "
            f"{b['max_realized_participation']*100:5.2f}% {'PASS' if ok else 'FAIL':>9s}"
        )
        if not ok:
            print(f"       binding: {', '.join(failed)}")

    rep.GROSS_FRACTION_RISK_ON = original

    passing = [r for r in rows if r["all_floors_pass"]]
    if passing:
        best = max(passing, key=lambda r: r["gross"])
        b = best["results"]["BASELINE_100K"]
        base = rows[0]["results"]["BASELINE_100K"]
        print(f"\nlargest gross with all twenty floors passing: {best['gross']:.2f}")
        print(f"  annualised {b['annualized_return']*100:.2f}% against "
              f"{base['annualized_return']*100:.2f}% at the inherited 0.50")
        print(f"  drawdown {b['max_drawdown_fraction']*100:.2f}% against the 10% floor")
        print(f"  Sharpe {b['daily_sharpe']:.3f} against {base['daily_sharpe']:.3f}")
    else:
        print("\nno gross on the ladder passes all twenty floors")

    if args.out:
        payload = {"lookback": LOOKBACK, "hold": HOLD, "ladder": GROSS_LADDER,
                   "rows": [{k: v for k, v in r.items() if k != "results"} for r in rows],
                   "detail": {str(r["gross"]): r["results"] for r in rows}}
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
