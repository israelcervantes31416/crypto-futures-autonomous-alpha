---
id: lineage-027-state-hold-fast-arm
type: lineage
status: closed-no-pass
updated: 2026-08-02
sources:
  - artifacts/freezes/m03_lineage_027_state_dependent_hold_development_contract.json
  - artifacts/results/m03_lineage_028_state_dependent_hold_checkpoint.md
---

# Lineage 027 — state hold, fast arm

## Mechanism

First test of a state-dependent holding period: hold **1** in the high idiosyncratic
tercile, 10 in the middle, flat in the low. Motivated by a measured per-day tail
spread of 58.9 bp at hold 1 in the high state, and by 0.98 daily autocorrelation
making the state anticipable rather than merely observed.

## Result: closed `NO_PASS`

Sharpe reached **1.430** at $100k against [[Lineage 026 - Idiosyncratic Gate]]'s
1.222, with walk-forward 1.362 and 1.566. But drawdown was 10.63%, breaching the
10% floor, and at $1m under adverse costs it **lost money**: −1.72% annual, 33.23%
drawdown, 1 of 5 positive years.

Its contract had recorded before the run that hold 1 turns the whole book over
daily and that participation caps, impact and slicing biting harder than a linear
proxy cost was the most likely failure mode. That is exactly how it failed, which
makes the failure informative rather than merely negative. See
[[Capacity and Execution]].

[[Lineage 028 - State Dependent Hold]] buys the turnover back at hold 3 — 50.6 bp
per day against 58.9 — and recovers both $1m floors while raising Sharpe further.
Evidence:
[[artifacts/results/m03_lineage_028_state_dependent_hold_checkpoint|Lineage-028 checkpoint]].