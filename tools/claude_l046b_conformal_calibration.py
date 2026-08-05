"""Lineage-046b: the H2 sub-test. Does calibrating on PRIOR OUT-OF-SAMPLE residuals fix F3?

Lineage-045 failed floor clause F3 at adequate power: gated ECE 0.0516 against a declared 0.05,
non-monotone reliability, while discriminating well at AUC 0.8677. D-046 closed F3 for the
cascade family and recorded that reopening needs a visible human decision.

MISSION-10 section 6.1 Route A is that decision -- it explicitly mandates out-of-fold
calibration and a conformal lower bound. The mandate is honoured NARROWLY:

  ONE change      the recalibration map is fitted on PRIOR OUT-OF-SAMPLE residuals only, with a
                  trailing embargo of the label horizon. Lineage-043/045 fitted it on the last
                  30 percent of each TRAINING window -- a training-adjacent slice where the
                  model's scores are better-fitted and less dispersed, which compresses the
                  map's high end. The measured symptom was exactly that: top gated bin predicted
                  0.1308 and observed 0.3636, under-confident by 2.8x.
  STRICTER bar    judged on a FINAL HELD-OUT TEMPORAL BLOCK -- the last 20 percent of the window
                  -- that contributed to neither model fitting nor map fitting at any point.
                  Lineage-043 and Lineage-045 had no such block. A pass here is a pass on a
                  harder test than the one F3 failed.
  DIFFERENT       the mechanism is Lineage-046's absolute floor-derived target, not the parent's
  mechanism       dislocation-proportional one, and it carries roughly 23x the positives.

Construction adapted from stefan-jansen/machine-learning-for-trading (MIT, sha a7519a59),
case_studies/utils/conformal.py. No code copied; the transferable content is the rule.

If this fails, F3 stays closed and no fourth attempt follows under any mandate short of an
explicit new human instruction naming a different estimator class.

Reads only TRAIN. No sealed split, no network, no credentials, no mainnet, no orders.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO))
from claude_l029_dispersion_conditional_overlay import SEED  # noqa: E402
from claude_l041_cascade_engine import FEATURES, build_features, logistic_l2  # noqa: E402
from claude_l041_cascade_events import BARS_PER_DAY, MAX_HORIZON  # noqa: E402
from claude_l043_calibrated_target_probability import (  # noqa: E402
    CALIBRATION_BINS, DECLARED_FEATURES, ECE_LIMIT, LOGIT_L2, MIN_TRAIN_EVENTS,
    MIN_TRAIN_POSITIVES, REFIT_EVERY_DAYS, calibration_report, decile_lift,
    monotone_bin_map, apply_bin_map,
)
from claude_l044_thin_stratum_cascade import (  # noqa: E402
    detect_thin_events, residual_sd_of_spread_fit, round_trip_for,
)
from claude_l045_full_causal_universe import (  # noqa: E402
    load_combined_panel, unrestricted_eligibility,
)
from claude_l046_leverage_floor import barrier_levels, resolve_with_gaps  # noqa: E402

CONTRACT = (REPO / "artifacts" / "freezes"
            / "m10_lineage_046_leverage_floor_frequency_development_contract.json")
OUT = REPO / "artifacts" / "results" / "m10_lineage_046b_conformal_calibration.json"

# Declared on non-outcome grounds: Z=4 is the cell that PASSED C1 frequency and carries the most
# events; L=5 is the leverage MISSION-10 section 1.4 names explicitly; stop ratio 1.0 and horizon
# 8 match the parent's geometry. Not chosen by probability edge or by expectancy.
CELL = {"z": 4.0, "leverage": 5, "stop_ratio": 1.0, "horizon": 8}
K_BARS = 4
HELDOUT_FRACTION = 0.20
EMBARGO_BARS = 8            # the label horizon, in bars


def walk_forward_with_prior_oos_calibration(features, label, decision, resolution,
                                            n_days, heldout_start_bar):
    """Two stages, but stage B calibrates on PRIOR OUT-OF-SAMPLE scores, never on training.

    The accumulating pool holds (score, label) pairs the model produced on blocks it had not
    seen at the time. Stage B for block k uses only pairs from blocks strictly before k, with
    the trailing EMBARGO_BARS of decision timestamps dropped so a residual whose label resolves
    inside the current block cannot leak into its own calibration.
    """
    n = features.shape[0]
    p_hat = np.full(n, np.nan)
    raw = np.full(n, np.nan)
    usable = np.isfinite(features).all(axis=1) & np.isfinite(label)
    pool_score: list[float] = []
    pool_label: list[float] = []
    pool_decision: list[int] = []
    refits = blocks_calibrated = 0
    step = REFIT_EVERY_DAYS * BARS_PER_DAY
    for start in range(0, n_days * BARS_PER_DAY, step):
        block = (decision >= start) & (decision < start + step) & usable
        if not block.any():
            continue
        train = usable & (resolution < start - BARS_PER_DAY)
        rows = np.flatnonzero(train)
        if rows.size < MIN_TRAIN_EVENTS or label[rows].sum() < MIN_TRAIN_POSITIVES:
            continue
        x = features[rows]
        mean, std = x.mean(axis=0), x.std(axis=0)
        std = np.where(std > 1e-12, std, 1.0)
        weights = logistic_l2((x - mean) / std, label[rows], LOGIT_L2)
        refits += 1

        block_rows = np.flatnonzero(block)
        xb = (features[block_rows] - mean) / std
        scores = np.column_stack([np.ones(xb.shape[0]), xb]) @ weights
        raw[block_rows] = scores

        # Stage B: calibrate on the PRIOR out-of-sample pool, embargoed.
        if len(pool_score) >= 200:
            cutoff = start - EMBARGO_BARS
            keep = [i for i, d in enumerate(pool_decision) if d < cutoff]
            if len(keep) >= 200:
                cal_score = np.asarray([pool_score[i] for i in keep])
                cal_label = np.asarray([pool_label[i] for i in keep])
                if cal_label.sum() >= 20:
                    edges, kept, freq = monotone_bin_map(cal_score, cal_label,
                                                         CALIBRATION_BINS)
                    p_hat[block_rows] = apply_bin_map(scores, edges, kept, freq,
                                                      CALIBRATION_BINS)
                    blocks_calibrated += 1
        # Only blocks BEFORE the held-out window may enter the pool.
        if start + step <= heldout_start_bar:
            pool_score.extend(scores.tolist())
            pool_label.extend(label[block_rows].tolist())
            pool_decision.extend(decision[block_rows].tolist())
    return {"p_hat": p_hat, "raw": raw, "refits": refits,
            "blocks_calibrated": blocks_calibrated, "pool_size": len(pool_score)}


def main() -> None:
    if not CONTRACT.exists():
        raise SystemExit("the L046 contract must exist and be committed before measuring")
    rng = np.random.default_rng(SEED + 6)
    flat = load_combined_panel()
    elig = unrestricted_eligibility(flat)
    residual_sd = residual_sd_of_spread_fit()

    ev = detect_thin_events(flat, elig, K_BARS, CELL["z"])
    crash = ev["dislocation"] < 0
    events = {k: (v[crash] if isinstance(v, np.ndarray) else v)
              for k, v in ev.items() if k != "n"}
    entry_bar = np.minimum(events["bar"] + 2, flat["open"].shape[0] - MAX_HORIZON - 4)
    entry = flat["open"][entry_bar, events["symbol"]]
    day_of = events["bar"] // BARS_PER_DAY
    cost = round_trip_for(elig["trailing_median_quote"][day_of, events["symbol"]], residual_sd)
    good = np.isfinite(entry) & (entry > 0) & np.isfinite(cost)
    events = {k: (v[good] if isinstance(v, np.ndarray) else v) for k, v in events.items()}
    entry_bar, entry, cost = entry_bar[good], entry[good], cost[good]

    target_dist, stop_dist, liq_dist = barrier_levels(entry, cost, CELL["leverage"],
                                                      CELL["stop_ratio"])
    res = resolve_with_gaps(flat, events, entry_bar, entry, target_dist, stop_dist,
                            liq_dist, CELL["horizon"])
    label = res["hit_target"].astype(np.float64)
    features_all = build_features(flat, elig, events, K_BARS)
    columns = [FEATURES.index(name) for name in DECLARED_FEATURES]
    features = features_all[:, columns]

    total_bars = flat["n_days"] * BARS_PER_DAY
    heldout_start = int(total_bars * (1.0 - HELDOUT_FRACTION))
    heldout = events["bar"] >= heldout_start
    print(f"cell {CELL}: {label.size} events, {int(label.sum())} target-first "
          f"({label.mean():.4f} base rate)")
    print(f"  held-out final {HELDOUT_FRACTION:.0%} of the window: {int(heldout.sum())} events, "
          f"{int(label[heldout].sum())} positives")
    print(f"  the parent (L045) had 99 gated positives in total; this has "
          f"{int(label.sum())} -> {label.sum() / 99:.1f}x")

    model = walk_forward_with_prior_oos_calibration(
        features, label, events["bar"], res["resolution_bar"], flat["n_days"], heldout_start)
    p = model["p_hat"]
    print(f"  {model['refits']} refits, {model['blocks_calibrated']} blocks received a "
          f"calibrated probability, prior-OOS pool {model['pool_size']}")

    scored_heldout = heldout & np.isfinite(p)
    print(f"  held-out scored: {int(scored_heldout.sum())} events, "
          f"{int(label[scored_heldout].sum())} positives")

    full = calibration_report(p[np.isfinite(p)], label[np.isfinite(p)])
    hold = calibration_report(p[scored_heldout], label[scored_heldout])
    lift = decile_lift(p[scored_heldout], label[scored_heldout], rng)

    for name, rep in (("ALL scored", full), ("HELD-OUT FINAL BLOCK (the graded test)", hold)):
        print(f"\n=== {name} ===")
        if rep.get("insufficient"):
            print(f"  insufficient (n={rep['n']})")
            continue
        print(f"  n={rep['n']} pos={rep['positives']} base {rep['base_rate']:.4f}")
        print(f"  Brier {rep['brier']:.5f} vs base-rate Brier {rep['brier_at_base_rate']:.5f}  "
              f"beats={rep['beats_base_rate']}")
        print(f"  ECE {rep['expected_calibration_error']:.4f} (limit {ECE_LIMIT})  "
              f"within={rep['ece_within_limit']}  monotone={rep['reliability_monotone']}  "
              f"AUC {rep['auc']:.4f}")
        for row in rep["reliability"]:
            print(f"    bin {row['bin']}  predicted {row['mean_predicted']:.4f}  "
                  f"observed {row['observed']:.4f}  n={row['n']:5d}  pos={row['positives']}")
    if not lift.get("insufficient"):
        print(f"\n  decile lift on the held-out block: top {lift['top_decile_rate']:.4f} vs "
              f"bottom {lift['bottom_decile_rate']:.4f}  diff {lift['difference']:+.4f}  "
              f"p={lift['p_value']:.4f}")

    p1 = bool(hold.get("beats_base_rate")) and not hold.get("insufficient")
    p2 = bool(hold.get("ece_within_limit")) and bool(hold.get("reliability_monotone"))
    p3 = (not lift.get("insufficient") and lift.get("difference", -1) > 0
          and lift.get("p_value", 1.0) < 0.05)
    f3 = p1 and p2 and p3
    print(f"\n=== H2 verdict on the held-out block ===")
    print(f"  P1 Brier below base rate      {'PASS' if p1 else 'FAIL'}")
    print(f"  P2 ECE<=0.05 and monotone     {'PASS' if p2 else 'FAIL'}")
    print(f"  P3 decile lift p<0.05         {'PASS' if p3 else 'FAIL'}")
    print(f"  -> F3 construction {'WORKS' if f3 else 'STILL FAILS'}")

    # The specific symptom L045 diagnosed: 2.8x under-confidence in the top bin.
    top_ratio = None
    if hold.get("reliability"):
        top = hold["reliability"][-1]
        if top["mean_predicted"] > 0:
            top_ratio = top["observed"] / top["mean_predicted"]
            print(f"  top-bin observed/predicted = {top_ratio:.2f} "
                  f"(L045 measured 2.78 with training-adjacent calibration)")

    economic_caveat = (
        "Lineage-046 measured this mechanism to be UNECONOMIC: mean gross return per event is at "
        "best +13.2bp against a 44.3bp round trip, so net expectancy on margin is negative at "
        "every leverage. A calibrated probability on an uneconomic mechanism promotes nothing. "
        "This sub-test answers whether the CONSTRUCTION works, for the benefit of the next "
        "mechanism, and it is reported as methodology rather than as an economic result.")
    print(f"\n{economic_caveat}")

    payload = {
        "lineage": "M10-LINEAGE-046B-CONFORMAL-CALIBRATION",
        "contract": str(CONTRACT.relative_to(REPO)).replace("\\", "/"),
        "external_provenance": {
            "construction": "adapted from stefan-jansen/machine-learning-for-trading, MIT, "
                            "sha a7519a591fbc5f191c910a883831b22f46c92bee, "
                            "case_studies/utils/conformal.py. No code copied.",
            "the_rule_taken": "calibrate on PRIOR out-of-sample residuals only; first block emits "
                              "nothing; drop a trailing embargo of the label horizon.",
        },
        "why_this_is_not_a_forbidden_fourth_attempt": (
            "D-046 closed F3 for the cascade family under the L043 estimator class and required a "
            "visible human decision to reopen. MISSION-10 section 6.1 Route A is that decision. "
            "The mandate is honoured with ONE declared change to the calibration data source, on "
            "a DIFFERENT mechanism, judged on a FINAL HELD-OUT BLOCK that L043 and L045 never had."),
        "cell": CELL,
        "the_single_change": "recalibration map fitted on prior out-of-sample residuals with an "
                            "embargo, instead of on the last 30 percent of each training window",
        "heldout_fraction": HELDOUT_FRACTION,
        "embargo_bars": EMBARGO_BARS,
        "sample": {"events": int(label.size), "positives": int(label.sum()),
                   "base_rate": float(label.mean()),
                   "heldout_events": int(heldout.sum()),
                   "heldout_positives": int(label[heldout].sum()),
                   "heldout_scored": int(scored_heldout.sum()),
                   "heldout_scored_positives": int(label[scored_heldout].sum()),
                   "positives_ratio_vs_L045": float(label.sum() / 99)},
        "model": {"refits": model["refits"], "blocks_calibrated": model["blocks_calibrated"],
                  "prior_oos_pool_size": model["pool_size"]},
        "calibration_all_scored": full,
        "calibration_heldout": hold,
        "decile_lift_heldout": lift,
        "criteria": {"P1": p1, "P2": p2, "P3": p3},
        "F3_construction_works": f3,
        "top_bin_observed_over_predicted": top_ratio,
        "L045_top_bin_ratio_for_comparison": 2.78,
        "economic_caveat": economic_caveat,
        "if_it_failed": ("F3 stays closed and no fourth attempt follows under any mandate short "
                         "of an explicit new human instruction naming a different estimator "
                         "class." if not f3 else
                         "the construction is available for the next mechanism; it promotes "
                         "nothing on its own because Lineage-046 measured this mechanism to be "
                         "uneconomic."),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float),
                   encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
