"""Was losing those seven unusually costly, or is the candidate fragile to losing any seven?

`claude_delisted_name_exposure.py` measured that striking the seven names which no longer
trade costs 22.6% of PnL per campaign, and concluded the seven were disproportionately good
picks. That conclusion has an obvious competing explanation which the measurement cannot
distinguish on its own: maybe the candidate is simply fragile to losing ANY seven names, and
nothing about those particular seven matters.

The two readings point in opposite directions operationally:

  the seven were unusually good  -> a one-off haircut, and attrition is otherwise cheap
  the book is generically fragile -> every future delisting costs, and delistings are certain

So this draws random attrition sets and places the observed loss inside their distribution.
Gross is held FIXED at the candidate's operating value rather than re-derived per draw: a gross
ladder per draw would multiply the cost by eight and, worse, would confound attrition damage
with the ladder's 0.05 granularity. Return and p95 drawdown at a fixed gross are directly
comparable across draws, which is what a distribution needs.

Declared before running: the observed seven-name loss is judged against the random seven-name
distribution by percentile. Below the 25th percentile means those names really were better than
average and the pick-quality reading holds. Between the 25th and 75th means the reading is
WRONG and the honest conclusion is generic fragility. Recorded now so the verdict is not chosen
after seeing where the point lands.

Reads only TRAIN plus already-acquired post-seal data. No network, no credentials, no seal.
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
from claude_l029_dispersion_conditional_overlay import SEED, bootstrap_p95_drawdown  # noqa: E402
from claude_l034_short_warmup_gate import metrics  # noqa: E402
from claude_l035_leg_concentration import run as run_l035  # noqa: E402

SURVIVAL = REPO / "artifacts" / "results" / "m08_frozen_universe_forward_survival.json"
OUT = REPO / "artifacts" / "results" / "m08_universe_attrition_curve.json"

LEGS, GROSS = 8, 0.50
ATTRITION_SIZES = [2, 4, 7, 10, 14]
DRAWS_PER_SIZE = 8
LOW_PERCENTILE, HIGH_PERCENTILE = 25.0, 75.0


def _measure(panel, keep_mask, rng_boot):
    p = dict(panel)
    p["membership"] = panel["membership"] & keep_mask[None, :]
    r = run_l035(p, GROSS, LEGS)
    m = metrics(r["_daily_pnl"], r["capital"])
    b = bootstrap_p95_drawdown(r["_daily_pnl"], r["capital"], rng_boot)
    return {
        "annualized_return": m["annualized_return"],
        "daily_sharpe": m["daily_sharpe"],
        "boot_p95_drawdown": b["boot_p95"],
        "total_pnl": float(r["total_pnl"]),
        "campaigns": int(r["campaigns"]),
        "mean_eligible_per_day": float(p["membership"].sum(axis=1).mean()),
    }


def main() -> None:
    survival = json.loads(SURVIVAL.read_text(encoding="utf-8"))
    gone = sorted(row["symbol"] for row in survival["missing_detail"])

    panel = rep.load_panel()
    symbols = [str(s) for s in panel["symbols"]]
    n_sym = len(symbols)
    draw_rng = np.random.default_rng(SEED)

    full = _measure(panel, np.ones(n_sym, dtype=bool), np.random.default_rng(SEED))
    print(f"full universe, legs {LEGS}, gross {GROSS:.2f}: "
          f"{full['annualized_return']*100:6.2f}%  sharpe {full['daily_sharpe']:5.3f}  "
          f"p95DD {full['boot_p95_drawdown']*100:5.2f}%")

    observed_mask = np.array([s not in set(gone) for s in symbols])
    observed = _measure(panel, observed_mask, np.random.default_rng(SEED))
    print(f"observed delisting of {len(gone)}: {observed['annualized_return']*100:6.2f}%  "
          f"sharpe {observed['daily_sharpe']:5.3f}  "
          f"p95DD {observed['boot_p95_drawdown']*100:5.2f}%  "
          f"retention {observed['annualized_return']/full['annualized_return']*100:5.1f}%")

    curve = {}
    print(f"\nrandom attrition, {DRAWS_PER_SIZE} draws per size, gross fixed:")
    for k in ATTRITION_SIZES:
        rows = []
        for draw in range(DRAWS_PER_SIZE):
            drop = draw_rng.choice(n_sym, size=k, replace=False)
            mask = np.ones(n_sym, dtype=bool)
            mask[drop] = False
            row = _measure(panel, mask, np.random.default_rng(SEED))
            row["dropped"] = sorted(symbols[j] for j in drop)
            row["retention"] = (row["annualized_return"] / full["annualized_return"]
                                if full["annualized_return"] else None)
            rows.append(row)
        rets = np.array([r["retention"] for r in rows], dtype=float)
        curve[str(k)] = {
            "draws": rows,
            "retention_mean": float(rets.mean()),
            "retention_min": float(rets.min()),
            "retention_max": float(rets.max()),
            "retention_p25": float(np.percentile(rets, LOW_PERCENTILE)),
            "retention_p75": float(np.percentile(rets, HIGH_PERCENTILE)),
        }
        print(f"  drop {k:2d}: retention mean {rets.mean()*100:5.1f}%  "
              f"p25 {np.percentile(rets, LOW_PERCENTILE)*100:5.1f}%  "
              f"p75 {np.percentile(rets, HIGH_PERCENTILE)*100:5.1f}%  "
              f"range [{rets.min()*100:5.1f}%, {rets.max()*100:5.1f}%]")

    k_obs = str(len(gone))
    observed_retention = observed["annualized_return"] / full["annualized_return"]
    verdict, percentile = None, None
    if k_obs in curve:
        rets = np.array([r["retention"] for r in curve[k_obs]["draws"]], dtype=float)
        percentile = float((rets < observed_retention).mean() * 100.0)
        if observed_retention < curve[k_obs]["retention_p25"]:
            verdict = "PICK_QUALITY_READING_HOLDS"
        elif observed_retention > curve[k_obs]["retention_p75"]:
            verdict = "THE_DELISTED_NAMES_WERE_BELOW_AVERAGE_PICKS"
        else:
            verdict = "PICK_QUALITY_READING_IS_WRONG_GENERIC_FRAGILITY"

    slope = None
    xs = np.array([float(k) for k in ATTRITION_SIZES])
    ys = np.array([curve[str(k)]["retention_mean"] for k in ATTRITION_SIZES])
    if xs.size >= 2:
        slope = float(np.polyfit(xs, ys, 1)[0])

    payload = {
        "test": "m08_universe_attrition_curve",
        "question": "was losing those seven unusually costly, or is the candidate fragile to "
                    "losing any seven names?",
        "candidate": {"legs_per_side": LEGS, "gross": GROSS},
        "gross_held_fixed_reason": "a gross ladder per draw would multiply cost by eight and "
                                   "confound attrition damage with the ladder's 0.05 granularity",
        "full_universe": full,
        "observed_delisting": {**observed, "names": gone, "retention": observed_retention},
        "random_attrition_curve": curve,
        "observed_percentile_within_matched_random_draws": percentile,
        "decision_rule_declared_before_running": {
            "below_p25": "PICK_QUALITY_READING_HOLDS",
            "between_p25_and_p75": "PICK_QUALITY_READING_IS_WRONG_GENERIC_FRAGILITY",
            "above_p75": "THE_DELISTED_NAMES_WERE_BELOW_AVERAGE_PICKS",
        },
        "verdict": verdict,
        "mean_retention_slope_per_name_lost": slope,
        "draws_per_size": DRAWS_PER_SIZE,
        "limitation": f"{DRAWS_PER_SIZE} draws per size is a coarse distribution. It is enough to "
                      "separate a left-tail point from a central one and not enough to quote a "
                      "precise percentile, and the percentile is reported with that caveat.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")

    print(f"\nobserved retention {observed_retention*100:.1f}% sits at percentile "
          f"{percentile:.0f} of matched random draws" if percentile is not None else "")
    if slope is not None:
        print(f"mean retention slope: {slope*100:+.2f} pp of return per name lost")
    print(f"verdict: {verdict}")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
