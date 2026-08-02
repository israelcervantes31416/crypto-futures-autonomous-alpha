---
id: lineage-021-volatility-managed-momentum
type: lineage
status: awaiting-selection-authorization
updated: 2026-08-02
sources:
  - artifacts/results/m03_lineages_015_021_checkpoint.md
  - docs/research/M03_LINEAGE_021_CAUSAL_VOLATILITY_OVERLAY_SPEC.md
  - artifacts/freezes/m03_lineage_021_selection_2026h1_freeze.json
  - artifacts/results/m03_lineage_021_claude_independent_reproduction_checkpoint.md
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

## Independent reproduction — CORROBORATED

Claude Code wrote a second engine from the contract, specs and checksummed cache
without reading the Codex engine. It reproduces 20/20 floors: baseline $33,995.92
against $33,252.52 (+2.24%), adverse $31,415.81 against $31,350.68 (+0.21%),
Sharpe 1.153, PF 1.240, DD 8.37%, 5/5 years, 15 quarters. Remaining gaps are
definitional — the contract does not say which symbol-share ratio or market
impact functional form it means. Evidence:
[[artifacts/results/m03_lineage_021_claude_independent_reproduction_checkpoint|independent reproduction checkpoint]].

## Lumpiness the headline hides

The reproduction surfaced two facts the five-year statistics conceal. The overlay
is risk-off on 1,050 of 1,706 days (61.5%), so its dominant effect is a permanent
~66% de-gearing rather than regime timing. And 2023 contributes 53.1% of baseline
PnL in 20% of the days: excluding it the candidate earns 4.34% at Sharpe 0.868,
below its own 5% floor. The median 154-day window annualises to 3.47% and the
median 365-day window to 3.42%; 30.1% of five-month windows are negative. The
`leave_best_year_positive` floor misses this because it tests sign, not
magnitude. Median best-symbol share over positive 154-day windows is 0.736
against 0.208 on the full sample — see [[Risks]] and [[Capacity and Execution]].

## Gate

[[Splits and Gates]] records 2026H1 as
`SEALED_UNACQUIRED_AWAITING_HUMAN_AUTHORIZATION`. Freeze `cb5fe635…` permits one
exact evaluation only after authorization. TEST and CONFIRMATION remain sealed.
`independent_cross_agent_reproduction = CORROBORATED_DEVELOPMENT_SCOPE`.

The frozen gate has measured power 13.7% and size 1.2% on 154-day windows, so a
`NO_PASS` is the likely outcome even if 2026H1 behaves exactly like DEVELOPMENT.
A sample-aware re-specification was built and rejected on its own evidence: it
reaches 27.1% power at 7.6% size, cutting power/size from 11.8x to 3.6x. Floors
are not relaxed and the freeze is unchanged.
