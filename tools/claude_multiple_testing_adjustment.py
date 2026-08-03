"""What is Lineage-021's DEVELOPMENT result worth, given it is the survivor of a search?

Twenty-three lineages have been predeclared and closed in this project. Lineage-021
is the one that passed. Its DEVELOPMENT statistics are therefore conditional on
that search, and no amount of within-sample robustness testing removes the
conditioning. This is the deepest criticism of the candidate and the project has
never put a number on it.

The honest framing: if K independent strategies are tried on noise and the best is
kept, the best one's t-statistic is the maximum of K draws, not a single draw. The
question is how surprising Lineage-021's t is under that null.

Reported as a selection-adjusted p-value across a range of effective K, because
the true number of independent tries is unknowable -- 23 lineages, but each
contained variants, and the lineages are not mutually independent.

Measurement only. Nothing is fitted, selected or promoted. TRAIN only.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import ANNUALIZATION_DAYS, Scenario, load_panel, run

# Lineages predeclared and closed in this project, per PROJECT_STATE.
DECLARED_LINEAGES = 23
SIM_DRAWS = 200_000
SEED = 20260802


def normal_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    panel = load_panel()
    result = run(panel, Scenario("BASELINE_100K"))
    pnl = result["_daily_pnl"]
    n_days = len(pnl)
    years = n_days / ANNUALIZATION_DAYS

    sharpe = float(pnl.mean() / pnl.std(ddof=1) * np.sqrt(ANNUALIZATION_DAYS))
    t_stat = sharpe * math.sqrt(years)

    print(f"Lineage-021 DEVELOPMENT: Sharpe {sharpe:.3f} over {years:.2f} years")
    print(f"  single-test t-statistic          {t_stat:6.2f}")
    print(f"  single-test p-value (one-sided)  {1 - normal_cdf(t_stat):8.4f}")

    rng = np.random.default_rng(SEED)
    print(f"\nselection-adjusted, best-of-K under a zero-alpha null ({SIM_DRAWS:,} simulations)")
    print(f"{'K tries':>9s} {'E[max t]':>10s} {'adjusted p':>12s} {'verdict':>26s}")
    rows = []
    for k in (1, 5, 10, DECLARED_LINEAGES, 50, 100, 250):
        draws = rng.standard_normal((SIM_DRAWS, k)).max(axis=1)
        adj_p = float((draws >= t_stat).mean())
        e_max = float(draws.mean())
        verdict = (
            "significant at 5%" if adj_p < 0.05
            else "suggestive" if adj_p < 0.15
            else "indistinguishable from luck"
        )
        rows.append({"k": k, "expected_max_t": e_max, "adjusted_p": adj_p})
        print(f"{k:9d} {e_max:10.2f} {adj_p:12.4f} {verdict:>26s}")

    # How much cleaner evidence would be needed to survive the search at K=23?
    target = float(np.quantile(rng.standard_normal((SIM_DRAWS, DECLARED_LINEAGES)).max(axis=1), 0.95))
    needed_years = (target / sharpe) ** 2
    print(f"\nTo clear 5% after adjusting for K={DECLARED_LINEAGES}, this Sharpe needs t >= {target:.2f},")
    print(f"which at Sharpe {sharpe:.3f} requires {needed_years:.1f} years of clean out-of-sample data")
    print(f"({needed_years - years:+.1f} beyond the {years:.1f} already used, and the remaining")
    print("unconsumed public holdout is 0.42 years).")

    payload = {
        "sharpe": sharpe,
        "years": years,
        "t_stat": t_stat,
        "single_test_p_one_sided": 1 - normal_cdf(t_stat),
        "declared_lineages": DECLARED_LINEAGES,
        "selection_adjusted": rows,
        "years_of_clean_data_needed_at_k23": needed_years,
        "unconsumed_public_holdout_years": 154 / ANNUALIZATION_DAYS,
        "caveats": [
            "lineages are not mutually independent, so K=23 overstates independent tries",
            "each lineage contained variants, so K=23 also understates total looks",
            "Lineage-021 carries evidence a pure-noise survivor would not: cross-venue "
            "replication, a losing exact inversion, funding independence and an "
            "independent cross-agent reproduction",
        ],
        "note": "measurement only; nothing fitted, selected or promoted",
    }
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
