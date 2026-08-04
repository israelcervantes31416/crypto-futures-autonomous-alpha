---
id: lineage-028-state-dependent-hold
type: lineage
status: development-pass-standing-candidate
updated: 2026-08-02
sources:
  - artifacts/freezes/m03_lineage_028_state_hold_turnover_balanced_development_contract.json
  - artifacts/results/m03_lineage_028_state_dependent_hold_checkpoint.md
  - artifacts/results/m03_state_space_map.json
---

# Lineage 028 — state-dependent hold

## Mechanism

[[Lineage 026 - Idiosyncratic Gate]] with the **holding period chosen by the
dispersion state** instead of fixed at five days. High idiosyncratic tercile holds
3, middle holds 10, low stands flat. Signal, universe, gross, costs, funding,
netting, 16-slice execution, participation cap, gap policy and the 28d/60%/0.25
overlay are untouched.

Every horizon sweep in this project varied a **fixed** hold. The measured per-day
tail spread is 58.9 bp at hold 1 in the high tercile decaying to 26.4 at hold 21,
peaks at hold 10 in the middle, and turns **negative past hold 2** in the low
tercile. The optimal horizon moves with the state, and that had never been tested.

Conditioning is legitimate because the state is persistent: autocorrelation 0.98 at
one day, 0.764 at ten. It is knowable in advance, not merely observed.

## Lineage-027 first, and why it failed

[[Lineage 027 - State Hold Fast Arm]] used hold 1 in the high tercile and reached
Sharpe 1.430 at $100k, but breached the drawdown floor at 10.63% and **lost money at
$1m adverse** (−1.72%, drawdown 33.23%). Its contract had recorded turnover at scale
as the most likely failure mode before the run. Lineage-028 buys that turnover back
at hold 3 for almost no loss of edge. See [[Capacity and Execution]].

## Result: 20/20 floors, promoted when it closed

Baseline 11.54% at **Sharpe 1.532** against Lineage-026's 1.222, PF 1.358, drawdown
8.77%, 5/5 years, zero-funding retention 92.5%, and **$1m 9.02% with $1m adverse
5.54%** — the two floors that killed Lineage-027 now pass with margin. Turnover
**falls** to $9.2m from $10.2m, so none of it is bought with trading.

At matched risk under the p95 rule in [[Risks]]: gross 0.40 for **9.24% annual**,
against 7.08% for Lineage-026, 6.13% for [[Lineage 024 - Horizon Ridge]] and 5.12%
for [[Lineage 021 - Volatility Managed Momentum]]. **+30.5% and +80%**, with higher
Sharpe and lower p95 drawdown. Walk-forward Sharpe improves in **both** windows,
1.419 and 1.720.

Two unsought side effects: scale improves, and **temporal concentration improves** —
2023 falls from 54% of PnL to 44.7% while 2021 rises from $4,260 to $10,171. That is
the concentration neither [[Lineage 022 - Maximum Breadth Momentum]] nor
[[Lineage 023 - Multi Mechanism Book]] could move.

## Blind-fit validation

Fitting the tercile-to-hold table on **2020-2022 alone**, blind to the test window,
recommends exactly the same mapping as the full sample: low 0, mid 5, high 3. The
mapping is a stable feature of the data rather than something the full-sample
version knew, so this candidate is **not materially contaminated on its mapping**.
Every prior overlay, horizon and gate in this project was TRAIN-selected with no way
to show the selection would have been made blind; this one can.

Five online-fitted policies, re-estimated on trailing data only, were replayed
through the full engine and **none beat the hand table** -- best 8.13% at Sharpe
1.216. Nine states over five years is about 56 observations each, so policy learning
here is estimation-noise limited, which is the same wall the ninety-configuration
signal screen hit.

The fragile component is located. The high arm is 3 in all three windows; the mid
arm is 5 early, 5 full and **flat in 2023-2024**. A more robust variant exists at
mid 0 -- trading only the high-dispersion third -- with the lowest drawdown at 5.68%
and the best late-window walk-forward at 1.891, for 7.72% instead of 9.24%. The
trade is **9.24% with a regime-dependent component or 7.72% without one**. See
[[artifacts/results/m03_adaptive_policy_and_table_stability_checkpoint|policy and stability checkpoint]].

## Costs and standing

TRAIN-informed in **three** rounds: conditioner from a ten-variable map, mapping
from a measured per-day table, and the high arm set to 3 only after hold 1 failed at
scale. Not a clean out-of-sample result. The counter-evidence to overfitting is the
two-window walk-forward improvement and the recovered $1m floors.

The low-dispersion third stands flat on 734 of 1,826 days, so the system depends
explicitly on dispersion being present. And **$1m adverse drawdown is 15.44%**
against the baseline's 8.77% — larger than any prior candidate and the clearest
remaining obstacle to size. Evidence:
[[artifacts/results/m03_lineage_028_state_dependent_hold_checkpoint|Lineage-028 checkpoint]].