"""Lineage-035: how many legs? A live-eligible integer with a strong prior.

Every candidate from Lineage-018 to Lineage-034 holds FOUR legs per side out of a
twenty-name point-in-time universe. That integer was inherited from Lineage-018 and has
never been examined, and unlike the dispersion percentile it costs nothing in warmup -- the
warmup stays at 29 days, so anything found here is live-eligible immediately.

There is a directional prediction from two independent measurements, so this is not a blind
sweep:

  Lineage-022 spread weight across the whole eligible cross-section and LOST 12.6% of
  return. Its recorded conclusion was that the edge lives in the tails and breadth dilutes
  a tail bet.
  Lineage-030's V2 did the same thing with a completely different, fitted signal and lost
  again -- 2.60% against 6.80% for the tails-only version.

If the edge lives in the tails, FEWER legs should beat four, and the cost should be higher
idiosyncratic risk rather than lower return. The risk-honest gross ladder prices exactly
that trade, so the comparison cannot be won by simply taking more concentration risk.

The bar is Lineage-024 at its risk-honest 6.13%, because that is the incumbent that can
actually operate. Robustness is required in every one of four rolling origins, which is the
standard adopted after a single-window test contaminated an earlier result.

Reads only TRAIN. No sealed split, no credentials, no network.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import claude_l021_independent_replay as rep  # noqa: E402
from claude_l029_dispersion_conditional_overlay import (  # noqa: E402
    DRAWDOWN_BUDGET, GROSS_LADDER, SEED, bootstrap_p95_drawdown, floors,
)
from claude_l034_short_warmup_gate import COMMON_GROSS, EVAL_DAYS, ORIGINS, metrics  # noqa: E402

OUT = REPO / "artifacts" / "results" / "m03_lineage_035_leg_concentration.json"

LOOKBACK, HOLD = 14, 5
LEG_LADDER = [2, 3, 4, 5, 6, 8]
INCUMBENT_LEGS = 4
L024_RISK_HONEST = 0.0613
WARMUP_DAYS = 29


def run(panel, gross, legs, scenario=None):
    """The only thing that moves is LEGS_PER_SIDE. Everything else is Lineage-024 frozen."""
    sc = scenario or rep.Scenario("BASELINE_100K")
    g0, l0 = rep.GROSS_FRACTION_RISK_ON, rep.LEGS_PER_SIDE
    rep.GROSS_FRACTION_RISK_ON = gross
    rep.LEGS_PER_SIDE = legs
    rep.MINIMUM_ELIGIBLE_SYMBOLS = 2 * legs
    try:
        return rep.run(panel, sc, lookback_days=LOOKBACK, hold_days=HOLD, causal_volume=True)
    finally:
        rep.GROSS_FRACTION_RISK_ON = g0
        rep.LEGS_PER_SIDE = l0
        rep.MINIMUM_ELIGIBLE_SYMBOLS = 2 * l0


def main() -> None:
    panel = rep.load_panel()
    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = panel["close"].shape[0]
    rng = np.random.default_rng(SEED)

    def window(r, lo_ms, hi_ms):
        d = r["_days"]
        keep = (d >= lo_ms) & (d <= hi_ms)
        return metrics(r["_daily_pnl"][keep], r["capital"]) if keep.any() else None

    bounds = []
    for origin in ORIGINS:
        lo = int(np.searchsorted(dates, np.datetime64(origin)))
        hi = min(lo + EVAL_DAYS, n) - 1
        bounds.append((origin, int(panel["day_ms"][lo]), int(panel["day_ms"][hi])))

    at_common = {legs: run(panel, COMMON_GROSS, legs) for legs in LEG_LADDER}
    incumbent = at_common[INCUMBENT_LEGS]
    print(f"at the common gross {COMMON_GROSS}, incumbent {INCUMBENT_LEGS} legs: "
          f"{incumbent['annualized_return']*100:.2f}%  sharpe {incumbent['daily_sharpe']:.3f}\n")

    results = {}
    for legs in LEG_LADDER:
        r = at_common[legs]
        per_origin, beats = {}, []
        for origin, lo_ms, hi_ms in bounds:
            inc = window(incumbent, lo_ms, hi_ms)
            cur = window(r, lo_ms, hi_ms)
            if inc is None or cur is None:
                continue
            better = cur["annualized_return"] > inc["annualized_return"]
            beats.append(better)
            per_origin[origin] = {"incumbent": inc, "variant": cur, "beats": bool(better)}
        results[str(legs)] = {
            "legs_per_side": legs,
            "full_sample": {k: v for k, v in r.items() if not k.startswith("_")},
            "per_origin": per_origin,
            "origins_beaten": int(sum(beats)), "origins_total": len(beats),
            "robust_across_all_origins": bool(beats and all(beats) and legs != INCUMBENT_LEGS),
        }
        tag = "  <- incumbent" if legs == INCUMBENT_LEGS else (
            "  ROBUST" if beats and all(beats) else "")
        print(f"  legs {legs}  ann {r['annualized_return']*100:6.2f}%  "
              f"sharpe {r['daily_sharpe']:5.3f}  pf {r['daily_profit_factor']:5.3f}  "
              f"dd {r['max_drawdown_fraction']*100:5.2f}%  "
              f"share {r['max_positive_symbol_share']*100:5.2f}%  "
              f"origins beaten {sum(beats)}/{len(beats)}{tag}")

    robust = [int(k) for k, v in results.items() if v["robust_across_all_origins"]]
    print(f"\nrobust across all {len(ORIGINS)} origins: {robust if robust else 'NONE'}")

    # Risk-honest comparison for every rung, because concentration buys return with
    # idiosyncratic risk and the whole question is whether it survives being priced.
    print("\nrisk-honest operating points (largest gross with bootstrap p95 drawdown <= 10%):")
    honest = {}
    for legs in LEG_LADDER:
        ladder = []
        for gross in GROSS_LADDER:
            r = run(panel, gross, legs)
            boot = bootstrap_p95_drawdown(r["_daily_pnl"], r["capital"], rng)
            ladder.append({"gross": gross, **metrics(r["_daily_pnl"], r["capital"]), **boot,
                           "within_budget_at_p95": bool(boot["boot_p95"] <= DRAWDOWN_BUDGET)})
        inside = [x for x in ladder if x["within_budget_at_p95"]]
        entry = {"ladder": ladder}
        if not inside:
            entry["operating_point"] = None
            print(f"  legs {legs}: no gross fits the drawdown budget")
        else:
            best = max(inside, key=lambda x: x["gross"])
            suite = {}
            for sc in rep.SCENARIOS:
                rr = run(panel, best["gross"], legs, scenario=sc)
                suite[sc.name] = {k: v for k, v in rr.items() if not k.startswith("_")}
            ok, failed = floors(suite)
            entry["operating_point"] = {
                **best, "floors_passed": ok, "floors_failed": failed,
                "beats_l024_risk_honest": bool(best["annualized_return"] > L024_RISK_HONEST),
                "one_million_baseline_annualized": suite["BASELINE_1M"]["annualized_return"],
                "one_million_adverse_annualized": suite["ADVERSE_1M"]["annualized_return"],
                "one_million_adverse_drawdown": suite["ADVERSE_1M"]["max_drawdown_fraction"],
                "warmup_days": WARMUP_DAYS, "scenarios": suite}
            print(f"  legs {legs}: gross {best['gross']:.2f} -> "
                  f"{best['annualized_return']*100:6.2f}%  sharpe {best['daily_sharpe']:5.3f}  "
                  f"p95DD {best['boot_p95']*100:5.2f}%  "
                  f"floors {'20/20' if ok else 'FAIL:' + ','.join(failed)}  "
                  f"$1m adv {suite['ADVERSE_1M']['annualized_return']*100:5.2f}%")
        honest[str(legs)] = entry

    payload = {
        "lineage": "M03-LINEAGE-035-LEG-CONCENTRATION",
        "what_moves": "LEGS_PER_SIDE only. Signal, hold, universe, overlay, gross, costs, "
                      "liquidity bound, slicing, participation cap and gap policy are Lineage-024 "
                      "frozen. Warmup stays 29 days, so anything found here is live-eligible.",
        "directional_prediction_from_prior_evidence": (
            "Lineage-022 diluted the tails across the full cross-section and lost 12.6%; "
            "Lineage-030's V2 did the same with a fitted signal and got 2.60% against 6.80% for "
            "tails only. If the edge lives in the tails, fewer than four legs should win, paying "
            "for it in idiosyncratic risk rather than return."),
        "bar": f"Lineage-024 risk-honest {L024_RISK_HONEST*100:.2f}%, the live-eligible incumbent",
        "cache_sha256": panel["cache_sha256"],
        "leg_ladder": LEG_LADDER, "incumbent_legs": INCUMBENT_LEGS,
        "common_gross": COMMON_GROSS, "origins": ORIGINS,
        "at_common_gross": results,
        "risk_honest": honest,
        "robust_across_all_origins": robust,
        "warmup_days": WARMUP_DAYS,
        "selection_accounting": f"{len(LEG_LADDER)} values of one inherited integer, direction "
                                f"predicted in advance from two independent prior measurements. "
                                f"Robustness required in all {len(ORIGINS)} origins.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
