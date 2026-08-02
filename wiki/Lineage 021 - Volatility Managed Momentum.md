---
id: lineage-021-volatility-managed-momentum
type: lineage
status: awaiting-selection-authorization
updated: 2026-08-01
sources:
  - artifacts/results/m03_lineages_015_021_checkpoint.md
  - docs/research/M03_LINEAGE_021_CAUSAL_VOLATILITY_OVERLAY_SPEC.md
  - artifacts/freezes/m03_lineage_021_selection_2026h1_freeze.json
---

# Lineage 021 — volatility-managed momentum

## Mechanism

Seven-day cross-sectional futures momentum, four long/four short legs and 14-day
overlapping vintages. [[Capacity and Execution]] uses account-level netting and
16 causal 15m slices. A market-volatility overlay reads 28 returns known at the
prior close; above 60% annualized volatility, aggregate desired gross falls from
50% to 12.5%.

## Evidence and limits

DEVELOPMENT 2020–2024 passed 20/20 frozen floors: 7.12% annual baseline, 6.72%
adverse, Sharpe 1.13, daily PF 1.234, DD 8.32%, 5/5 years, 15 quarters and direct
$1m baseline/adverse 6.35%/5.97%. Exact inversion lost and zero-funding retained
most PnL, supporting a price-momentum rather than carry mechanism.

This is not clean proof: the overlay was chosen after five TRAIN diagnostics.
Lineages 018–020 established, respectively, cross-venue replication, Binance
target-venue economics and executable capacity, but each failed a frozen gate
before the overlay. See the compact [[artifacts/results/m03_lineages_015_021_checkpoint|checkpoint]].

## Gate

[[Splits and Gates]] records 2026H1 as
`SEALED_UNACQUIRED_AWAITING_HUMAN_AUTHORIZATION`. Freeze `cb5fe635…` permits one
exact evaluation only after authorization. TEST and CONFIRMATION remain sealed.
`independent_cross_agent_reproduction = PENDING`.
