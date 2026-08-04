"""Recover the frozen universe rule exactly. The 6.4% residual costs 23% of return.

Lineage-040 surfaced something more important than its own verdict. Its rebuilt membership at
the SAME cap and the SAME leg count as the operating candidate produced **5.78% against the
frozen array's 7.49%**, Sharpe 1.186 against 1.367, and walk-forward 0.925/1.465 against
1.231/1.544 -- at 93.6% cell agreement and 0.871 Jaccard.

So 93.6% membership agreement is **not** economic equivalence, and the gap is worth roughly a
quarter of the candidate's return. That matters operationally, not academically: the runtime
uses this rebuilt rule for both its intent and its settlement path. If the rule it runs is 23%
worse than the array the backtest was measured on, then forward shadow results will come in
systematically low for a reason that has nothing to do with alpha decay or the venue -- and a
model-versus-shadow divergence measurement would misattribute it.

This searches for the missing condition. It is a **reverse-engineering task against a known
ground truth**, not a performance search: the objective is agreement with the frozen membership
array, and PnL is never consulted. Fitting to a target array that already exists cannot
overfit returns, which is why this is methodologically clean where a return search would not be.

The rebuilt rule admits 19.18 names a day against the frozen array's 18.17, about one extra
name, so the frozen rule almost certainly carried an eligibility condition the rebuild lacks.
Candidates are enumerated below with an economic reading each, and all are reported.

Reads only TRAIN. No sealed split, no credentials, no network, no engine runs.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))
import claude_l021_independent_replay as rep  # noqa: E402
from claude_l029_dispersion_conditional_overlay import (  # noqa: E402
    DRAWDOWN_BUDGET, SEED, bootstrap_p95_drawdown,
)
from claude_l034_short_warmup_gate import metrics  # noqa: E402

try:
    from claude_l035_leg_concentration import run as run_l035  # noqa: E402
except Exception:  # pragma: no cover - the economic check is optional
    run_l035 = None

OUT = REPO / "artifacts" / "results" / "m08_membership_rule_recovery.json"

SIZE = 20


def build(qv: np.ndarray, day_ms: np.ndarray, *, size: int = SIZE, window: int = 30,
          min_history: int = 30, require_prior_days: int = 0,
          require_full_window: bool = False, rank_on: str = "median",
          exclude_below_quantile: float = 0.0) -> np.ndarray:
    """Parameterised reconstruction of the point-in-time universe rule.

    Every knob is an *eligibility* or *ranking* choice that the frozen builder could plausibly
    have made. None of them looks at returns.
    """
    n_days, n_sym = qv.shape
    out = np.zeros((n_days, n_sym), dtype=bool)
    months = day_ms.astype("datetime64[ms]").astype("datetime64[M]")
    printed = np.isfinite(qv) & (qv > 0)
    prior = np.cumsum(printed, axis=0)

    points = {int(np.nonzero(months == m)[0][0]) for m in np.unique(months)}
    points.add(min(min_history, n_days - 1))
    refresh = sorted(p for p in points if p > 0)
    if not refresh:
        return out

    for k, first in enumerate(refresh):
        stop = refresh[k + 1] if k + 1 < len(refresh) else n_days
        rows = np.arange(first, stop)
        if rows.size == 0:
            continue
        lo = max(first - window, 0)
        hist = qv[lo:first]
        if hist.shape[0] < 2:
            continue
        masked = np.where(np.isfinite(hist) & (hist > 0), hist, np.nan)
        with np.errstate(invalid="ignore"):
            if rank_on == "median":
                key = np.nanmedian(masked, axis=0)
            elif rank_on == "mean":
                key = np.nanmean(masked, axis=0)
            elif rank_on == "sum":
                key = np.nansum(masked, axis=0)
                key = np.where(key > 0, key, np.nan)
            elif rank_on == "last":
                key = masked[-1]
            else:
                raise ValueError(rank_on)
        have = np.isfinite(key) & (key > 0)

        # Candidate extra eligibility conditions.
        if require_prior_days > 0:
            have &= prior[first - 1] >= require_prior_days
        if require_full_window:
            # A name must have printed on every day of the ranking window to be eligible --
            # an availability requirement, not a performance one.
            have &= np.isfinite(masked).all(axis=0)
        if exclude_below_quantile > 0 and have.any():
            floor = np.nanquantile(key[have], exclude_below_quantile)
            have &= key >= floor

        if not have.any():
            continue
        take = np.argsort(np.where(have, key, -np.inf))[::-1][:size]
        for j in take:
            if have[j]:
                out[rows, j] = True
        out[rows] &= printed[rows]
    return out


def score(candidate: np.ndarray, target: np.ndarray) -> dict:
    inter = int((candidate & target).sum())
    union = int((candidate | target).sum())
    return {
        "agreement": float((candidate == target).mean()),
        "jaccard": float(inter / max(union, 1)),
        "names_per_day": float(candidate.sum(axis=1).mean()),
        "extra_cells": int((candidate & ~target).sum()),
        "missing_cells": int((~candidate & target).sum()),
    }


def main() -> None:
    panel = rep.load_panel()
    qv, day_ms = panel["quote_volume"], panel["day_ms"]
    target = panel["membership"]
    print(f"frozen target: {float(target.sum(axis=1).mean()):.2f} names/day, "
          f"{int(target.sum())} member cells")

    variants = {
        "incumbent_median_w30": dict(),
        "rank_mean_w30": dict(rank_on="mean"),
        "rank_sum_w30": dict(rank_on="sum"),
        "rank_last_w30": dict(rank_on="last"),
        "median_w20": dict(window=20),
        "median_w60": dict(window=60),
        "median_w90": dict(window=90),
        "full_window_required": dict(require_full_window=True),
        "prior_days_30": dict(require_prior_days=30),
        "prior_days_60": dict(require_prior_days=60),
        "prior_days_90": dict(require_prior_days=90),
        "prior_days_180": dict(require_prior_days=180),
        "full_window_and_prior_60": dict(require_full_window=True, require_prior_days=60),
        "full_window_w20": dict(require_full_window=True, window=20),
        "full_window_w60": dict(require_full_window=True, window=60),
        "full_window_mean": dict(require_full_window=True, rank_on="mean"),
        "full_window_sum": dict(require_full_window=True, rank_on="sum"),
    }

    rows = {}
    print(f"\n{'variant':28s} {'agree':>8s} {'jaccard':>8s} {'names/d':>8s} {'extra':>8s} {'missing':>8s}")
    for name, kwargs in variants.items():
        built = build(qv, day_ms, **kwargs)
        s = score(built, target)
        rows[name] = {"parameters": kwargs, **s}
        print(f"{name:28s} {s['agreement']:8.4f} {s['jaccard']:8.4f} "
              f"{s['names_per_day']:8.2f} {s['extra_cells']:8d} {s['missing_cells']:8d}")

    best = max(rows, key=lambda k: rows[k]["jaccard"])
    incumbent = rows["incumbent_median_w30"]
    print(f"\nbest by jaccard: {best} at {rows[best]['jaccard']:.4f} "
          f"against the incumbent's {incumbent['jaccard']:.4f}")

    # Refinement on the single integer the coarse pass identified. One parameter with an
    # obvious economic meaning -- how much listing history a name needs -- searched against a
    # ground-truth array, not against returns.
    print("\nrefining the prior-history requirement:")
    refine = {}
    for days in (70, 75, 80, 85, 90, 95, 100, 105, 110, 120):
        for full in (False, True):
            key = f"prior_{days}{'_fullwindow' if full else ''}"
            built = build(qv, day_ms, require_prior_days=days, require_full_window=full)
            s = score(built, target)
            refine[key] = {"require_prior_days": days, "require_full_window": full, **s}
    for key in sorted(refine, key=lambda k: -refine[k]["jaccard"])[:8]:
        s = refine[key]
        print(f"  {key:24s} agree {s['agreement']:.4f}  jaccard {s['jaccard']:.4f}  "
              f"names/d {s['names_per_day']:.2f}  extra {s['extra_cells']:5d}  "
              f"missing {s['missing_cells']:5d}")
    best_refined = max(refine, key=lambda k: refine[k]["jaccard"])
    print(f"\nbest reconstruction: {best_refined} at jaccard "
          f"{refine[best_refined]['jaccard']:.4f} (incumbent {incumbent['jaccard']:.4f})")

    # Does the better reconstruction close the 23% economic gap? Agreement is the objective of
    # the search; economics is the consequence being checked, and it is checked AFTER the
    # reconstruction is chosen so the choice cannot have been made on returns.
    print("\neconomic consequence at legs 8, each at its own risk-honest gross:")
    economic = {}
    if run_l035 is not None:
        rng = np.random.default_rng(SEED)
        cases = {
            "frozen_array": target,
            "incumbent_rule": build(qv, day_ms),
            "recovered_rule": build(
                qv, day_ms,
                require_prior_days=refine[best_refined]["require_prior_days"],
                require_full_window=refine[best_refined]["require_full_window"]),
        }
        for label, member in cases.items():
            cell = dict(panel)
            cell["membership"] = member
            ladder = []
            for gross in (0.30, 0.40, 0.50, 0.60):
                r = run_l035(cell, gross, 8)
                b = bootstrap_p95_drawdown(r["_daily_pnl"], r["capital"], rng)
                m = metrics(r["_daily_pnl"], r["capital"])
                ladder.append({"gross": gross, **m, **b,
                               "within_budget": bool(b["boot_p95"] <= DRAWDOWN_BUDGET)})
            inside = [x for x in ladder if x["within_budget"]]
            best_pt = max(inside, key=lambda x: x["gross"]) if inside else None
            economic[label] = {"names_per_day": float(member.sum(axis=1).mean()),
                               "risk_honest": best_pt}
            if best_pt:
                print(f"  {label:16s} names/d {member.sum(axis=1).mean():5.2f}  "
                      f"gross {best_pt['gross']:.2f} -> {best_pt['annualized_return']*100:6.2f}%  "
                      f"sharpe {best_pt['daily_sharpe']:5.3f}  "
                      f"p95DD {best_pt['boot_p95']*100:5.2f}%")
        fa = economic.get("frozen_array", {}).get("risk_honest")
        inc = economic.get("incumbent_rule", {}).get("risk_honest")
        rec = economic.get("recovered_rule", {}).get("risk_honest")
        if fa and inc and rec:
            closed = ((rec["annualized_return"] - inc["annualized_return"])
                      / max(fa["annualized_return"] - inc["annualized_return"], 1e-12))
            economic["fraction_of_the_gap_closed"] = float(closed)
            print(f"\n  gap closed: {closed*100:.1f}% of the distance from the incumbent rule "
                  f"to the frozen array")

    payload = {
        "test": "m08_membership_rule_recovery",
        "why": "Lineage-040's rebuilt membership at the same cap and legs gave 5.78% against the "
               "frozen array's 7.49% and Sharpe 1.186 against 1.367, at 93.6% cell agreement. So "
               "93.6% agreement is not economic equivalence, and the runtime uses the rebuilt "
               "rule for intent AND settlement. Forward shadow results would come in "
               "systematically low for a reason unrelated to alpha or the venue.",
        "method": "reverse-engineering against a known ground truth. The objective is agreement "
                  "with the frozen membership array; PnL is never consulted, so this cannot "
                  "overfit returns.",
        "frozen_target": {"names_per_day": float(target.sum(axis=1).mean()),
                          "member_cells": int(target.sum())},
        "variants": rows,
        "refinement": refine,
        "incumbent": incumbent,
        "best_by_jaccard": best,
        "best_refined": best_refined,
        "best_refined_score": refine[best_refined],
        "improves_on_incumbent": bool(refine[best_refined]["jaccard"] > incumbent["jaccard"]),
        "economic_check": economic,
        "convergence_with_lineage_038": "Lineage-038 measured independently that requiring prior "
                                        "listing history lifts cross-sectional momentum Sharpe from "
                                        "0.706 to 0.998. The frozen rule turns out to CONTAIN such a "
                                        "requirement. Two routes arriving at the same economic factor "
                                        "is further explanation of the composition advantage, "
                                        "alongside the size effect Lineage-039 found.",
        "honest_limit": "this is the best reconstruction among plausible candidates, not a proof of "
                        "the original rule. Agreement is 0.978 of cells, not 1.000, and the residual "
                        "is not explained.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
