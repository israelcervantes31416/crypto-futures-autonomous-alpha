---
id: lineage-026-idiosyncratic-gate
type: lineage
status: development-pass-standing-candidate
updated: 2026-08-02
sources:
  - artifacts/freezes/m03_lineage_026_idiosyncratic_gate_development_contract.json
  - artifacts/results/m03_lineage_026_idiosyncratic_gate_checkpoint.md
  - artifacts/results/m03_conditional_sharpe_map.json
---

# Lineage 026 — idiosyncratic dispersion gate

## Mechanism

[[Lineage 024 - Horizon Ridge]] with **one addition and nothing else**: stand the
book completely flat when the trailing percentile rank of idiosyncratic share sits
in its bottom quintile. Signal, horizon, gross, universe, the 28d/60%/0.25 overlay,
costs, funding, netting, 16-slice execution and the gap policy are untouched, and
**no leverage is added anywhere**.

Idiosyncratic share is one minus the average pairwise correlation of eligible daily
returns over the prior 28 days. Cross-sectional momentum needs names moving for
different reasons; when crypto trades as one asset the ranking is noise.

## Why a gate rather than conviction sizing

A ten-conditioner quintile map of the realised 5-day tail spread found enormous
conditional variation — mean 101 bp with 796 bp stdev — and three conditioners that
survive walk-forward sign transfer. [[Lineage 025 - Conviction Sizing]] tried to
size on them and **lost to the crude binary overlay**.

The measurement explains why. For idiosyncratic share the mean-over-stdev ratio
runs **0.002 → 0.031 → 0.164 → 0.180 → 0.211** across quintiles. The bottom bucket
carries no risk-adjusted edge at all, so the value is in **not trading there**, not
in levering up where variance is also highest. See [[Mechanisms]].

## Result: 20/20 floors, promoted when it closed

Baseline 9.80% at Sharpe **1.222** against Lineage-024's 1.189, PF 1.262 against
1.233, drawdown 7.18%, 5/5 years and **16/19 quarters against 15**. 305 days stood
down.

**The walk-forward Sharpe improves in both windows at every threshold tested** —
0.911 and 1.543 at the 0.20 gate against 0.883 and 1.504 — which is the standard
that withdrew RANGE_POS and closed Lineage-025, and the first intervention to pass
it.

At matched risk under the p95 drawdown rule in [[Risks]]: gross 0.35 for **7.08%
annual**, against Lineage-024's 6.13% and Lineage-021's 5.12%. **+15.5% and +38%
respectively**, from a higher Sharpe carrying more gross inside an unchanged
drawdown budget.

## Cost and standing

The gate makes the system **explicitly dependent on cross-sectional dispersion**:
2022 falls from $3,053 to $588, because a correlated bear market is exactly when it
stands down. That concentrates the strategy into dispersion-rich regimes rather
than diversifying it, and is disclosed rather than netted away.

TRAIN-informed in two rounds — the variable came from a ten-conditioner map and the
survivors were re-ranked on ratio monotonicity after conviction sizing failed. Same
standing as the Lineage-021 overlay and the Lineage-024 horizon, not a clean
out-of-sample result. Evidence:
[[artifacts/results/m03_lineage_026_idiosyncratic_gate_checkpoint|Lineage-026 checkpoint]].