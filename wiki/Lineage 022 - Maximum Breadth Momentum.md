---
id: lineage-022-maximum-breadth-momentum
type: lineage
status: closed-no-pass
updated: 2026-08-02
sources:
  - docs/research/M03_LINEAGE_022_MAXIMUM_BREADTH_SPEC.md
  - artifacts/freezes/m03_lineage_022_maximum_breadth_development_contract.json
  - artifacts/results/m03_lineage_022_maximum_breadth_checkpoint.md
---

# Lineage 022 — maximum-breadth momentum

## Mechanism

The [[Lineage 021 - Volatility Managed Momentum]] candidate with `legs_per_side`
**deleted** rather than retuned. Eligible symbols are ranked by the same
seven-day causal momentum, the rank is demeaned and normalised to unit absolute
sum, so every eligible name carries a weight and the book is cash-neutral by
construction. Signal, lookback, hold, gross, universe, overlay 28d/60%/0.25,
funding, costs, netting and 16-slice execution are unchanged. Unequal weights
force a per-symbol liquidity bound; shortfall is deliberately not redistributed.

Predicted *ex ante* by the fundamental law, `IR ≈ IC · √breadth` — a prediction,
not a search. No grid, no threshold, no fallback.

## Result: closed `NO_PASS`

All twenty DEVELOPMENT floors passed, and every risk-adjusted and capacity
measure improved: Sharpe 1.153 → 1.232, PF 1.240 → 1.261, drawdown 8.37% →
7.43%, margin 37.8x → 42.7x, costs −17%, turnover −16%, and $1m replays 6.03% →
6.22% baseline and 5.13% → 5.32% adverse. Capacity decay from $100k to $1m fell
from 1.25 pp to 0.14 pp — see [[Capacity and Execution]].

It still failed four of five predeclared promotion criteria, three of them worse
than the candidate it was meant to replace: median 154-day return 2.93% against
3.47%, negative windows 31.4% against 30.1%, ex-best-year 3.70% against 4.34%.
Absolute return fell 12.6% while Sharpe rose only 6.9%, so the window
distribution shifted left faster than it narrowed. Partial improvement was
predeclared as failure.

## Why it matters anyway

2023's share of PnL is 53.1% under Lineage-021 and **54.3%** under Lineage-022.
Going from eight positions to the entire eligible universe moved it by one point.

The family's weakness is **temporal regime dependence, not cross-sectional
diversification failure**, and breadth provably cannot repair it. Lineages
018–022 individually fixed venue replication, target-venue economics, capacity,
netted execution, drawdown and breadth; the one-year dependence survived all of
them. Ex-2023 the family earns roughly 4% at Sharpe below 0.9. See [[Risks]],
[[Mechanisms]] and [[Open Questions]].

Evidence: [[artifacts/results/m03_lineage_022_maximum_breadth_checkpoint|Lineage-022 checkpoint]].
