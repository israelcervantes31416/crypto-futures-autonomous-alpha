---
id: lineage-025-conviction-sizing
type: lineage
status: closed-no-pass
updated: 2026-08-02
sources:
  - artifacts/freezes/m03_lineage_025_conditional_conviction_development_contract.json
  - artifacts/results/m03_lineage_026_idiosyncratic_gate_checkpoint.md
---

# Lineage 025 — conviction sizing

## Mechanism

Replace the binary 28d/60%/0.25 overlay of
[[Lineage 024 - Horizon Ridge]] with a continuous conviction score: the multiplier
is `2 × the mean trailing percentile rank` of three conditioners that survived a
walk-forward quintile map — idiosyncratic share, liquidity state and market
volatility inverted. A factor of two makes the expected multiplier one, so no
scaling constant is fitted.

## Result: closed `NO_PASS`

It lost to the crude binary overlay on both predeclared tests: at matched average
exposure 10.61% at Sharpe **1.035** against 9.79% at **1.189**, and at matched risk
**5.32% against 6.13%**.

Two of my own errors surfaced and are recorded rather than smoothed over. Average
gross was preserved against the *nominal* 0.5 instead of Lineage-024's *effective*
0.539, so the first run carried nearly twice the exposure and its doubled return
was leverage. And the mechanical explanation was wrong: the mean-over-stdev ratio is
**not** flat across quintiles, so the premise was sound and the construction was
not.

The failure is instructive. Averaging a strong conditioner with LIQUIDITY_STATE,
whose ratio monotonicity is 0.61 and dips at Q3, applying a linear map to a sharply
non-linear relationship, and doubling exposure where variance is highest each cost
Sharpe. [[Lineage 026 - Idiosyncratic Gate]] does the opposite intervention and
passes. Evidence:
[[artifacts/results/m03_lineage_026_idiosyncratic_gate_checkpoint|Lineage-026 checkpoint]].