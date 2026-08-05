"""Lineage-043: can a CALIBRATED probability of target-before-stop exist here at all?

Clause F3 of the binding economic floor requires one. Lineage-042 fails F3 by definition
because it is a rule and carries no probability, so until F3 can be satisfied nothing aggressive
promotes in this project regardless of its economics. That makes this the binding constraint on
the whole opportunistic engine.

Lineage-041 got AUC 0.528 with a Brier worse than the base rate and I closed it as "the model
adds nothing". The floor forces the better question: was the model uninformative, or was the
ESTIMATOR wrong for the target?

  WRONG OBJECT      least squares on a gross return whose maximum single value is +105 percent
                    is dominated by a handful of extremes. The object F3 asks about is a BINARY
                    first-passage event.
  WRONG OBJECTIVE   a raw logistic optimises discrimination. F3 asks for CALIBRATION. A model
                    with good AUC and useless calibration does not satisfy it, nor the reverse.
  TOO MANY KNOBS    nineteen features on roughly 350 positives is fitting noise. Six, declared.

So: binary label, six features, and a two-stage estimator where a monotone binned recalibration
map is fitted on a HELD-OUT TAIL of each training window -- never on the slice the logistic saw,
because recalibrating a model on its own training data just relabels its overconfidence.

Reads only TRAIN. No sealed split, no network, no credentials, no mainnet, no orders.

Contract: artifacts/freezes/m09_lineage_043_calibrated_target_probability_development_contract.json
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
from claude_l041_cascade_events import (  # noqa: E402
    BARS_PER_DAY, WALK_FORWARD_SPLIT, daily_eligibility, detect_events, load_flat_panel,
)
from claude_l042_magnitude_gated_cascade import (  # noqa: E402
    FROZEN, MAX_STOP, PRIMARY_ENTRY_OFFSET, PRIMARY_GATE, causal_gate, resolve,
)

CONTRACT = (REPO / "artifacts" / "freezes"
            / "m09_lineage_043_calibrated_target_probability_development_contract.json")
OUT = REPO / "artifacts" / "results" / "m09_lineage_043_calibrated_target_probability.json"

# Declared in the contract. Not searched.
DECLARED_FEATURES = ["abs_jump_z", "ofi_event", "volume_shock", "close_loc",
                     "breadth_extreme", "rv_expansion"]
LOGIT_L2 = 5.0
REFIT_EVERY_DAYS = 21
MIN_TRAIN_EVENTS = 400
MIN_TRAIN_POSITIVES = 40
TRAIN_GAP_BARS = BARS_PER_DAY
STAGE_A_FRACTION = 0.70
CALIBRATION_BINS = 5
ECE_LIMIT = 0.05
BOOTSTRAP_DRAWS = 2000


def monotone_bin_map(score: np.ndarray, label: np.ndarray, bins: int) -> tuple:
    """Empirical frequency per score-quantile bin, pooled until monotone.

    Pool-adjacent-violators on the bin frequencies. Coarse on purpose: the calibration slice
    is a fraction of a small window, and twenty bins on that would be noise dressed as
    resolution.
    """
    order = np.argsort(score, kind="stable")
    score, label = score[order], label[order]
    edges = np.quantile(score, np.linspace(0.0, 1.0, bins + 1))
    edges[0], edges[-1] = -np.inf, np.inf
    freq, weight = [], []
    for i in range(bins):
        upper = score <= edges[i + 1] if i == bins - 1 else score < edges[i + 1]
        m = (score >= edges[i]) & upper
        if m.sum() == 0:
            freq.append(np.nan)
            weight.append(0.0)
            continue
        freq.append(float(label[m].mean()))
        weight.append(float(m.sum()))
    freq = np.asarray(freq, dtype=np.float64)
    weight = np.asarray(weight, dtype=np.float64)
    keep = weight > 0
    freq, weight, kept = freq[keep], weight[keep], np.flatnonzero(keep)
    # Pool adjacent violators so the map cannot invert.
    i = 0
    while i < freq.size - 1:
        if freq[i] > freq[i + 1] + 1e-12:
            pooled = (freq[i] * weight[i] + freq[i + 1] * weight[i + 1]) / (
                weight[i] + weight[i + 1])
            freq[i] = pooled
            weight[i] = weight[i] + weight[i + 1]
            freq = np.delete(freq, i + 1)
            weight = np.delete(weight, i + 1)
            kept = np.delete(kept, i + 1)
            i = max(i - 1, 0)
        else:
            i += 1
    return edges, kept, freq


def apply_bin_map(score: np.ndarray, edges: np.ndarray, kept: np.ndarray,
                  freq: np.ndarray, bins: int) -> np.ndarray:
    """Map a score to its bin's empirical frequency, using the pooled monotone map."""
    raw_bin = np.clip(np.searchsorted(edges[1:-1], score, side="right"), 0, bins - 1)
    # After pooling, bin b maps to the last kept index that is <= b.
    lookup = np.full(bins, freq[0])
    for position, original in enumerate(kept):
        lookup[original:] = freq[position]
    return lookup[raw_bin]


def walk_forward_probability(features: np.ndarray, label: np.ndarray, decision: np.ndarray,
                             resolution: np.ndarray, n_days: int) -> dict:
    """Two-stage walk-forward probability. Stage B never sees stage A's training slice."""
    n = features.shape[0]
    p_hat = np.full(n, np.nan)
    raw_score = np.full(n, np.nan)
    usable = np.isfinite(features).all(axis=1) & np.isfinite(label)
    refits = 0
    step = REFIT_EVERY_DAYS * BARS_PER_DAY
    for start_bar in range(0, n_days * BARS_PER_DAY, step):
        block = (decision >= start_bar) & (decision < start_bar + step) & usable
        if not block.any():
            continue
        train = usable & (resolution < start_bar - TRAIN_GAP_BARS)
        rows = np.flatnonzero(train)
        if rows.size < MIN_TRAIN_EVENTS or label[rows].sum() < MIN_TRAIN_POSITIVES:
            continue
        rows = rows[np.argsort(decision[rows], kind="stable")]
        cut = int(round(STAGE_A_FRACTION * rows.size))
        fit_rows, cal_rows = rows[:cut], rows[cut:]
        if cal_rows.size < 40 or label[fit_rows].sum() < 10 or label[cal_rows].sum() < 3:
            continue
        x_fit = features[fit_rows]
        mean, std = x_fit.mean(axis=0), x_fit.std(axis=0)
        std = np.where(std > 1e-12, std, 1.0)
        weights = logistic_l2((x_fit - mean) / std, label[fit_rows], LOGIT_L2)

        def score_of(idx: np.ndarray) -> np.ndarray:
            xs = (features[idx] - mean) / std
            return np.column_stack([np.ones(xs.shape[0]), xs]) @ weights

        cal_score = score_of(cal_rows)
        edges, kept, freq = monotone_bin_map(cal_score, label[cal_rows], CALIBRATION_BINS)
        block_rows = np.flatnonzero(block)
        raw_score[block_rows] = score_of(block_rows)
        p_hat[block_rows] = apply_bin_map(raw_score[block_rows], edges, kept, freq,
                                          CALIBRATION_BINS)
        refits += 1
    return {"p_hat": p_hat, "raw_score": raw_score, "refits": refits, "usable": usable}


def calibration_report(p: np.ndarray, y: np.ndarray, bins: int = CALIBRATION_BINS) -> dict:
    ok = np.isfinite(p) & np.isfinite(y)
    p, y = p[ok], y[ok]
    if p.size < 30:
        return {"n": int(p.size), "insufficient": True}
    base = float(y.mean())
    brier = float(np.mean((p - y) ** 2))
    brier_base = float(np.mean((base - y) ** 2))
    edges = np.unique(np.quantile(p, np.linspace(0.0, 1.0, bins + 1)))
    table, ece = [], 0.0
    for i in range(edges.size - 1):
        upper = p <= edges[i + 1] if i == edges.size - 2 else p < edges[i + 1]
        m = (p >= edges[i]) & upper
        if m.sum() < 5:
            continue
        predicted, observed = float(p[m].mean()), float(y[m].mean())
        table.append({"bin": len(table) + 1, "mean_predicted": predicted,
                      "observed": observed, "n": int(m.sum()),
                      "positives": int(y[m].sum())})
        ece += (m.sum() / p.size) * abs(predicted - observed)
    monotone = all(table[i]["observed"] <= table[i + 1]["observed"] + 1e-9
                   for i in range(len(table) - 1)) if len(table) > 1 else False
    pos, neg = p[y == 1], p[y == 0]
    auc = float("nan")
    if pos.size and neg.size:
        auc = float((pos[:, None] > neg[None, :]).mean()
                    + 0.5 * (pos[:, None] == neg[None, :]).mean())
    return {"n": int(p.size), "positives": int(y.sum()), "base_rate": base,
            "brier": brier, "brier_at_base_rate": brier_base,
            "beats_base_rate": brier < brier_base,
            "expected_calibration_error": float(ece),
            "ece_within_limit": bool(ece <= ECE_LIMIT),
            "reliability_monotone": bool(monotone),
            "reliability": table, "auc": auc}


def decile_lift(p: np.ndarray, y: np.ndarray, rng, draws: int = BOOTSTRAP_DRAWS) -> dict:
    ok = np.isfinite(p) & np.isfinite(y)
    p, y = p[ok], y[ok]
    if p.size < 60:
        return {"n": int(p.size), "insufficient": True}
    lo_cut, hi_cut = np.quantile(p, 0.10), np.quantile(p, 0.90)
    bottom, top = y[p <= lo_cut], y[p >= hi_cut]
    if bottom.size < 10 or top.size < 10:
        return {"n": int(p.size), "insufficient": True}
    observed = float(top.mean() - bottom.mean())
    pooled = np.concatenate([top, bottom])
    n_top = top.size
    count = 0
    for _ in range(draws):
        shuffled = rng.permutation(pooled)
        if float(shuffled[:n_top].mean() - shuffled[n_top:].mean()) >= observed:
            count += 1
    return {"n": int(p.size), "top_decile_rate": float(top.mean()),
            "bottom_decile_rate": float(bottom.mean()), "top_n": int(top.size),
            "bottom_n": int(bottom.size), "difference": observed,
            "p_value": (count + 1) / (draws + 1)}


def main() -> None:
    if not CONTRACT.exists():
        raise SystemExit("the L043 contract must exist and be committed before measuring")
    rng = np.random.default_rng(SEED + 2)
    flat = load_flat_panel()
    elig = daily_eligibility(flat)
    all_events = detect_events(flat, elig, FROZEN["k"], FROZEN["z"])
    mask = all_events["dislocation"] < 0
    events = {k: (v[mask] if isinstance(v, np.ndarray) else v)
              for k, v in all_events.items() if k != "n"}
    features_all = build_features(flat, elig, events, FROZEN["k"])
    columns = [FEATURES.index(name) for name in DECLARED_FEATURES]
    features = features_all[:, columns]

    d = np.abs(events["dislocation"])
    outcomes = resolve(flat, events, side=1, target_dist=FROZEN["target"] * d,
                       stop_dist=np.minimum(FROZEN["stop"] * d, MAX_STOP),
                       horizon=FROZEN["horizon"], entry_offset=PRIMARY_ENTRY_OFFSET)
    label = outcomes["hit_target"].astype(np.float64)
    gate, _ = causal_gate(events, PRIMARY_GATE)

    print(f"events {events['bar'].size}, target-first {int(label.sum())} "
          f"({label.mean() * 100:.2f}%), gated {int(gate.sum())} of which target-first "
          f"{int(label[gate].sum())}")
    print(f"features: {', '.join(DECLARED_FEATURES)}")

    model = walk_forward_probability(features, label, events["bar"],
                                     outcomes["resolution_bar"], flat["n_days"])
    p = model["p_hat"]
    scored = np.isfinite(p)
    print(f"\n{model['refits']} refits, {int(scored.sum())} of {p.size} events scored")

    full = calibration_report(p, label)
    gated = calibration_report(p[gate], label[gate])
    lift_full = decile_lift(p, label, rng)
    lift_gated = decile_lift(p[gate], label[gate], rng)

    for name, rep in (("ALL scored events", full), ("GATED subset (what F3 governs)", gated)):
        print(f"\n=== {name} ===")
        if rep.get("insufficient"):
            print(f"  n={rep['n']} -- insufficient to report calibration")
            continue
        print(f"  n={rep['n']}  positives={rep['positives']}  base rate {rep['base_rate']:.4f}")
        print(f"  Brier {rep['brier']:.5f} vs base-rate Brier {rep['brier_at_base_rate']:.5f}  "
              f"beats={rep['beats_base_rate']}")
        print(f"  ECE {rep['expected_calibration_error']:.4f} (limit {ECE_LIMIT})  "
              f"within={rep['ece_within_limit']}  monotone={rep['reliability_monotone']}  "
              f"AUC {rep['auc']:.4f}")
        for row in rep["reliability"]:
            print(f"    bin {row['bin']}  predicted {row['mean_predicted']:.4f}  "
                  f"observed {row['observed']:.4f}  n={row['n']:5d}  pos={row['positives']}")

    print(f"\n=== decile lift ===")
    for name, lift in (("all", lift_full), ("gated", lift_gated)):
        if lift.get("insufficient"):
            print(f"  {name}: insufficient (n={lift['n']})")
            continue
        print(f"  {name}: top {lift['top_decile_rate']:.4f} (n={lift['top_n']}) vs bottom "
              f"{lift['bottom_decile_rate']:.4f} (n={lift['bottom_n']})  "
              f"diff {lift['difference']:+.4f}  p={lift['p_value']:.4f}")

    p1 = bool(gated.get("beats_base_rate")) and not gated.get("insufficient")
    p2 = bool(gated.get("ece_within_limit")) and bool(gated.get("reliability_monotone"))
    p3 = (not lift_gated.get("insufficient")
          and lift_gated.get("difference", -1) > 0
          and lift_gated.get("p_value", 1.0) < 0.05)
    f3_met = p1 and p2 and p3

    print(f"\n=== VERDICT against the declared criteria ===")
    print(f"  P1 calibration beats base rate on the GATED subset : {'PASS' if p1 else 'FAIL'}")
    print(f"  P2 ECE <= {ECE_LIMIT} and reliability monotone (gated) : {'PASS' if p2 else 'FAIL'}")
    print(f"  P3 top decile beats bottom decile, p < 0.05 (gated)  : {'PASS' if p3 else 'FAIL'}")
    print(f"  F3 SATISFIED: {'YES' if f3_met else 'NO'}")
    if not p1:
        print("  CLOSURE as predeclared: no aggressive mechanism in the cascade family can "
              "satisfy F3 at this sample size. The family is blocked from promotion under the "
              "floor until the EVENT COUNT grows -- which prospective accumulation and thinner "
              "names can do and further TRAIN work cannot.")
    elif not f3_met:
        print(f"  closure does NOT trigger: it was tied to P1, which PASSED. The failure is the "
              f"calibration TOLERANCE at ECE {gated['expected_calibration_error']:.4f} against "
              f"a limit of {ECE_LIMIT}, with a monotone reliability table.")
        print("  Any further attempt needs a NEW contract. This one declared one estimator, one "
              "feature set and one bin count, and changing any of them now -- having seen that "
              "ECE missed by 0.012 -- would be the retuning predeclaration exists to prevent.")
    print(f"\n  sample correction against my own contract: I declared 'roughly 350 positives'; "
          f"there are {int(label.sum())} in total, {int(label[gate].sum())} gated and "
          f"{gated.get('positives', 0)} scored-and-gated. The 14% I used was the parent's hit "
          f"rate over TAKEN trades, not a whole-sample base rate. My error, and it made the test "
          f"harder than designed.")
    print(f"  what this says about L041's closure: I wrote 'the model adds nothing'. The "
          f"decision was right, the reasoning was wrong -- AUC moves 0.528 -> "
          f"{full['auc']:.3f} on all events and {gated['auc']:.3f} on the gated subset once the "
          f"target is binary and the estimator matches it. That 0.886 rests on "
          f"{gated.get('positives', 0)} positives and is far too fragile to lean on.")

    payload = {
        "lineage": "M09-LINEAGE-043-CALIBRATED-TARGET-PROBABILITY",
        "contract": str(CONTRACT.relative_to(REPO)).replace("\\", "/"),
        "purpose": "clause F3 of the binding economic floor requires a calibrated probability of "
                   "target before stop. This measures whether one can exist here at all.",
        "frozen_from_parent": {**FROZEN, "max_stop": MAX_STOP,
                               "entry_offset": PRIMARY_ENTRY_OFFSET,
                               "gate_percentile": PRIMARY_GATE},
        "features_declared": DECLARED_FEATURES,
        "model": {"stage_a": "L2 logistic, L2=5.0, six standardised features",
                  "stage_b": f"monotone binned recalibration, {CALIBRATION_BINS} bins, fitted on "
                             f"the last {int((1 - STAGE_A_FRACTION) * 100)}% of each training "
                             f"window so it never sees stage A's slice",
                  "refits": model["refits"], "refit_every_days": REFIT_EVERY_DAYS,
                  "min_train_events": MIN_TRAIN_EVENTS,
                  "min_train_positives": MIN_TRAIN_POSITIVES},
        "sample": {"events": int(events["bar"].size),
                   "target_first_total": int(label.sum()),
                   "base_rate": float(label.mean()),
                   "gated_events": int(gate.sum()),
                   "gated_target_first": int(label[gate].sum()),
                   "events_scored": int(scored.sum())},
        "calibration_all_scored": full,
        "calibration_gated_subset": gated,
        "decile_lift_all": lift_full,
        "decile_lift_gated": lift_gated,
        "criteria": {"P1_calibration_gated": p1, "P2_ece_and_monotone_gated": p2,
                     "P3_decile_lift_gated": p3},
        "F3_satisfied": f3_met,
        "verdict": ("F3_SATISFIED" if f3_met else
                    ("F3_NOT_MET_CALIBRATION_TOLERANCE" if p1 and p3 else
                     "F3_NOT_SATISFIABLE_AT_THIS_SAMPLE_SIZE")),
        "predeclared_closure_triggered": not p1,
        "closure_note": (
            "the contract tied CLOSURE to P1 failing. P1 PASSED, so closure does NOT trigger: "
            "this is not a measurement that the cascade family can never satisfy F3. The "
            "failure is specifically the calibration TOLERANCE, P2, at "
            f"ECE {gated.get('expected_calibration_error', float('nan')):.4f} against a "
            f"declared limit of {ECE_LIMIT}, with a reliability table that IS monotone."
            if p1 else
            "P1 failed, so the predeclared closure triggers: no aggressive mechanism in this "
            "family can satisfy F3 at this sample size."),
        "sample_correction_against_the_contract": (
            "the contract declared 'roughly 14 percent target-hit rate, so roughly 350 "
            "positives in total'. Measured, the base rate over ALL events is 3.84 percent and "
            "there are 97 positives in total, 41 inside the gated set and only 12 inside the "
            "scored gated set. The 14 percent figure was the hit rate over the parent's 84 "
            "TAKEN trades after the gate and the portfolio caps, and using it as a whole-sample "
            "base rate was my error. The correction makes the test HARDER than the one I "
            "designed, not easier, and it is recorded rather than quietly absorbed."),
        "what_this_says_about_the_parent_closure": (
            "Lineage-041's modelling line was closed with the words 'the model adds nothing'. "
            "That reasoning was wrong even though the decision was right: with a binary "
            "first-passage target, six features instead of nineteen and a held-out "
            "recalibration slice, AUC moves from 0.528 to 0.648 on all events and 0.886 on the "
            "gated subset. The estimator was the problem, not the question. The 0.886 rests on "
            "12 positives and is far too fragile to lean on, but the direction is measured."),
        "consequence": (
            "F3 is met; L042 loses one of its three independent blocks and the remaining two "
            "-- multiple testing and the monotone decay of D-042 -- still prevent promotion."
            if f3_met else
            "the cascade family stays blocked from promotion under the floor, on the calibration "
            "tolerance rather than on the impossibility of calibration. Any further attempt "
            "needs a NEW contract: this one declared one estimator, one feature set and one bin "
            "count, and adjusting any of them now -- after seeing that ECE missed by 0.012 -- "
            "would be exactly the retuning the predeclaration exists to prevent."),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float),
                   encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
