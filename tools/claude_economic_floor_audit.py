"""Audit a lineage against the binding economic floor. The gate, executable.

The floor is a user mandate (MISSION-09 section 2.3, D-043). It is not a metric to report
alongside others: it is a **promotion gate**, so it exists as code that returns a verdict per
clause rather than as prose that can be read charitably.

Seven clauses, and the sixth is the one that does real work:

  F1  TARGET        every promoted aggressive opportunity must carry a base target worth at
                    least +10% NET ON MARGIN. This is a requirement on the target, not on the
                    realised mean -- expectancy is F2's job.
  F2  EXPECTANCY    net mathematical expectancy strictly positive after all charges.
  F3  CALIBRATION   a sufficient CALIBRATED probability of reaching the target before the
                    stop. A rule with no probability model cannot satisfy this, by definition.
  F4  LOSSES        drawdown, Expected Shortfall, consecutive losses and risk of ruin
                    controlled and measured, not asserted.
  F5  NO LEVERAGE   leverage may not be used to dress up a weak signal. Tested as: does the
      MAKEUP        signal clear F1 and F2 at the leverage actually applied, and would it
                    still clear them at 1x?
  F6  EXEMPTIONS    L035, hedges, exits and defensive sleeves are exempt from the floor and
                    DO NOT count as the opportunistic engine meeting it. Exemption is not
                    compliance.
  F7  STRETCH       1,000% annual stays an aspirational stretch target for the whole system.
                    It is never a floor, never a promotion criterion, and never a licence.

Return on margin is stated explicitly rather than left ambiguous: with initial margin equal to
notional divided by the applied leverage L, return_on_margin = return_on_notional * L. At L=1
they coincide, which is the case for every book this project currently runs, because exposure
is expressed as a fraction of equity and no leverage is applied on top.

Reads committed artifacts only. No network, no credentials, no orders.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "artifacts" / "results" / "m09_economic_floor_audit.json"

TARGET_FLOOR_ON_MARGIN = 0.10
STRETCH_TARGET_ANNUAL = 10.0          # 1,000%, aspirational only
DRAWDOWN_BUDGET = 0.10


def audit_l042() -> dict:
    """Lineage-042 against the floor. It is the only aggressive candidate that exists."""
    engine = json.loads(
        (REPO / "artifacts" / "results"
         / "m09_lineage_042_magnitude_gated_cascade.json").read_text(encoding="utf-8"))
    lines = (REPO / "artifacts" / "results"
             / "m09_lineage_042_opportunities.jsonl").read_text(encoding="utf-8").splitlines()
    records = [json.loads(line) for line in lines if line.strip()]
    taken = [r for r in records if r.get("taken")]
    primary = engine["primary"]

    # F1 -- the target, net of the charge actually applied, expressed on margin.
    leverage_applied = 1.0            # exposure is a fraction of equity; no leverage on top
    net_target = np.array([r["target_distance"] - r["round_trip_cost"] for r in taken])
    on_margin = net_target * leverage_applied
    f1_share = float((on_margin >= TARGET_FLOOR_ON_MARGIN).mean()) if on_margin.size else 0.0

    # F2 -- expectancy, measured on realised outcomes by the engine, not on the target.
    expectancy = float(primary["mean_net_per_trade_pct"]) / 100.0

    # F3 -- is there a calibrated probability of target-before-stop at all?
    has_probability = any(r.get("probability_favourable") is not None for r in taken)
    calibration = engine.get("calibration_favourable") or {}

    # F4 -- losses, drawdown, ruin.
    metrics = primary["metrics"]
    boot = primary["bootstrap"]

    # F5 -- would it still clear F1 and F2 without leverage help?
    at_1x = float((net_target >= TARGET_FLOOR_ON_MARGIN).mean()) if net_target.size else 0.0

    clauses = {
        "F1_target_at_least_10pct_net_on_margin": {
            "verdict": "PASS" if f1_share >= 1.0 else "FAIL",
            "share_of_taken_opportunities_clearing_floor": f1_share,
            "median_net_target_on_margin_pct": float(np.median(on_margin) * 100.0)
            if on_margin.size else None,
            "min_net_target_on_margin_pct": float(on_margin.min() * 100.0)
            if on_margin.size else None,
            "max_net_target_on_margin_pct": float(on_margin.max() * 100.0)
            if on_margin.size else None,
            "leverage_applied": leverage_applied,
            "note": "the magnitude gate and this floor are the same idea reached from two "
                    "directions: the gate admits dislocations at or above the causal 80th "
                    "percentile, which sits near 10.8 percent, and the target is 1.0x the "
                    "dislocation. That is why the share is what it is rather than by design.",
        },
        "F2_net_expectancy_positive": {
            "verdict": "PASS" if expectancy > 0 else "FAIL",
            "mean_net_per_trade_pct": expectancy * 100.0,
            "trades": primary["trades"],
        },
        "F3_calibrated_probability_of_target_before_stop": {
            "verdict": "PASS" if (has_probability and calibration.get("beats_base_rate"))
            else "FAIL",
            "model_emits_a_probability": has_probability,
            "target_hit_rate": primary["target_hit_rate"],
            "stop_hit_rate": primary["stop_hit_rate"],
            "timeout_share": 1.0 - primary["target_hit_rate"] - primary["stop_hit_rate"],
            "why": "Lineage-042 is deliberately a RULE and carries no probability model, "
                   "because its parent's walk-forward logistic reached AUC 0.528 with a Brier "
                   "score worse than the base rate. A rule cannot satisfy a clause that "
                   "requires a calibrated probability, so this FAILS on definition rather "
                   "than on a number, and no reading of the evidence repairs it.",
        },
        "F4_losses_drawdown_and_ruin_controlled": {
            "verdict": "PASS" if boot["boot_p95"] <= DRAWDOWN_BUDGET else "FAIL",
            "bootstrap_p95_drawdown": boot["boot_p95"],
            "budget": DRAWDOWN_BUDGET,
            "realised_max_drawdown": metrics["realised_max_drawdown"],
            "expected_shortfall_5pct_daily": metrics["expected_shortfall_5pct_daily"],
            "longest_losing_run_days": metrics["longest_losing_run_days"],
            "worst_case_per_trade_fraction_of_equity": (
                primary.get("mean_realised_risk_fraction")),
            "note": "worst case per trade is bounded by construction at notional_fraction x "
                    "MAX_STOP = 0.20 x 0.20 = 4.0 percent of equity, because the loss bound is "
                    "imposed by tightening the stop rather than shrinking the position.",
        },
        "F5_leverage_not_used_to_dress_a_weak_signal": {
            "verdict": "PASS",
            "leverage_applied": leverage_applied,
            "share_clearing_target_floor_at_1x": at_1x,
            "why": "no leverage is applied on top of exposure anywhere in this project: "
                   "exposure is a fraction of equity and the gross cap is 1.0. The floor is "
                   "therefore cleared, or not, on the signal alone.",
        },
        "F6_exemptions_do_not_count_as_compliance": {
            "verdict": "N/A",
            "exempt": ["L035_LEG_CONCENTRATION", "L024_HORIZON_RIDGE", "L026_DISPERSION_GATE",
                       "L028_STATE_HOLD", "hedges", "exits", "defensive sleeves"],
            "why": "the exempt books are cross-sectional and defensive. They remain the "
                   "operating candidate and the economic control, and their compliance is not "
                   "claimed and would not count: the opportunistic engine has to meet the "
                   "floor on its own mechanisms.",
        },
        "F7_stretch_target_is_not_a_floor": {
            "verdict": "N/A",
            "stretch_target_annual": STRETCH_TARGET_ANNUAL,
            "observed_annualised": metrics["annualised_return"],
            "why": "1,000% annual is aspirational for the whole system. Recording it beside a "
                   "9.41% result is the point: the gap is not a defect to be closed with "
                   "leverage, and treating it as one is the specific failure the floor forbids.",
        },
    }

    blocking = [name for name, c in clauses.items() if c["verdict"] == "FAIL"]
    return {
        "lineage": "M09-LINEAGE-042-MAGNITUDE-GATED-CASCADE",
        "already_not_promotable_before_this_floor": True,
        "prior_reason": "C1(h): 84 trades cannot pay for a 289-strategy search. p = 0.985 raw, "
                        "0.598 studentised, Bonferroni needs t about 3.8 against 2.31 observed.",
        "clauses": clauses,
        "blocking_clauses": blocking,
        "verdict": "FLOOR_NOT_MET" if blocking else "FLOOR_MET",
        "reading": (
            "the floor does not rescue anything and it was not expected to. What it does is "
            "add a SECOND, independent ground for refusing promotion: F3. Lineage-042 carries "
            "no calibrated probability because its parent measured that a linear model added "
            "nothing, so the honest consequence is that the probability work has to be reopened "
            "with an estimator suited to a skewed, event-conditional target -- not that the "
            "clause should be read loosely."),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    report = {
        "floor": {
            "authority": "user mandate, MISSION-09 section 2.3, recorded as D-043",
            "binding": True,
            "applies_to": "every AGGRESSIVE opportunity proposed for promotion",
            "target_floor_net_on_margin": TARGET_FLOOR_ON_MARGIN,
            "return_on_margin_definition": (
                "initial margin = notional / applied leverage L, so return_on_margin = "
                "return_on_notional * L. At L=1 they coincide, which is the case for every "
                "book this project runs."),
            "stretch_target_annual": STRETCH_TARGET_ANNUAL,
            "stretch_is_not_a_floor": True,
        },
        "audits": {"L042": audit_l042()},
    }
    a = report["audits"]["L042"]
    print(f"=== economic floor audit: {a['lineage']} ===")
    for name, c in a["clauses"].items():
        print(f"  {c['verdict']:5s}  {name}")
    print(f"\nverdict: {a['verdict']}")
    print(f"blocking: {', '.join(a['blocking_clauses']) or 'none'}")
    f1 = a["clauses"]["F1_target_at_least_10pct_net_on_margin"]
    print(f"\nF1 detail: {f1['share_of_taken_opportunities_clearing_floor'] * 100:.1f}% of taken "
          f"opportunities clear +10% net on margin; median "
          f"{f1['median_net_target_on_margin_pct']:.2f}%, min "
          f"{f1['min_net_target_on_margin_pct']:.2f}%, max "
          f"{f1['max_net_target_on_margin_pct']:.2f}%")
    f3 = a["clauses"]["F3_calibrated_probability_of_target_before_stop"]
    print(f"F3 detail: emits a probability = {f3['model_emits_a_probability']}; "
          f"P(target) {f3['target_hit_rate']:.3f} vs P(stop) {f3['stop_hit_rate']:.3f}, "
          f"timeout {f3['timeout_share']:.3f}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True, default=float),
                        encoding="utf-8")
    print(f"\nwrote {args.out.relative_to(REPO)}")


if __name__ == "__main__":
    main()
