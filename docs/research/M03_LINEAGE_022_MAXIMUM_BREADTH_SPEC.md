# M03 Lineage-022 — maximum-breadth cross-sectional momentum

Date frozen before economic replay: 2026-08-02

Status: `PREDECLARED_AWAITING_DEVELOPMENT_REPLAY`

Canonical DEVELOPMENT contract SHA-256: recorded in
`artifacts/freezes/m03_lineage_022_maximum_breadth_development_contract.json`
and hashed into `PROJECT_STATE.md` on closure.

## Decision

Lineage-021 passed 20/20 DEVELOPMENT floors and was independently reproduced by
a second engine (+2.24% baseline, +0.21% adverse, same verdict). The alpha is
real. Its problem is consistency, not existence.

The independent reproduction measured what the five-year headline hides. The
median 154-day window annualises to 3.47% and the median 365-day window to
3.42%, both under the 5% promotion floor. 30.1% of five-month windows are
negative. 2023 carries 53.1% of PnL in 20% of the days; excluding it the
candidate earns 4.34% at Sharpe 0.868. The median best-symbol share over
positive 154-day windows is 0.736 against 0.208 on the full sample. The frozen
2026H1 gate therefore has 13.7% power: it would return `NO_PASS` on its own
DEVELOPMENT distribution 86% of the time.

Eight positions drawn from a roughly 18-symbol point-in-time universe is the
mechanical cause of both the concentration and the window variance. The
fundamental law of active management predicts the fix before any replay:
`IR ≈ IC · √breadth`. This is a prediction, not a search.

## The change, and the parameter it removes

Lineage-022 changes exactly one thing: how the cross-sectional signal becomes
weights. `legs_per_side` is **deleted**, not retuned. There is no grid, no
threshold and no fallback rule anywhere in this replay.

For each new vintage the eligible set is unchanged from Lineage-021 —
point-in-time membership, finite causal momentum, finite first-slice open,
finite liquidity bound and finite consecutive closes, with at least eight
eligible symbols. Then:

- Rank the eligible symbols by seven-day causal momentum, ascending, `r = 0..n-1`.
- Demean the rank: `w_i = r_i − (n−1)/2`, so the book is cash-neutral by
  construction.
- Normalise `w_i ← w_i / Σ|w_j|`, so `Σ|w| = 1`.
- Give the vintage the same gross budget as before, `capital × 0.5 / 14`, and
  set each symbol's intended notional to `budget × |w_i|`, signed by `w_i`.

Linear rank weighting is the canonical cross-sectional construction and carries
no free parameter. Total gross, universe, signal, lookback, hold, overlay
28d/60%/0.25, funding, costs, account netting, 16-slice execution, the 2%
participation cap and the fail-closed gap policy are byte-identical to
Lineage-021.

## Forced consequence for liquidity sizing

Lineage-021 used "one common leg notional bounded by the minimum liquidity
bound across its eight legs". That rule only coheres when every leg is
equal-weighted. With rank weights the legs are unequal by construction, so the
only consistent generalisation is a **per-symbol** bound: each symbol's intended
notional is capped at its own 0.25% trailing-20-window 10th-percentile bound.

Any shortfall from a binding cap is **not** redistributed. Redistributing would
quietly concentrate the book into the most liquid names and would be an
optimisation smuggled in as plumbing. Realised gross may therefore sit below
target; that is accepted and reported.

This change is forced by the weighting scheme, not chosen for performance, and
is declared here before any number is observed.

## Predeclared decision rule

Lineage-022 replaces Lineage-021 as the promotion candidate only if it repairs
the measured failure mode without weakening anything already frozen. All of:

1. All twenty Lineage-021 DEVELOPMENT floors still pass, unchanged.
2. Median 154-day annualised return ≥ 5% (Lineage-021: 3.47%).
3. Fraction of negative 154-day windows < 20% (Lineage-021: 30.1%).
4. Annualised return excluding the best calendar year ≥ 5% (Lineage-021: 4.34%).
5. Measured 2026H1-gate power on 154-day windows > 13.7%, at size ≤ 2%.

Criterion 4 is a new floor that tests **magnitude**, closing the gap found in
`leave_best_year_positive`, which tests only sign and therefore passed a
candidate earning 4.34% against a 5% bar.

Failing any criterion closes Lineage-022. Lineage-021 then remains the standing
candidate and the 2026H1 decision reverts to the user unchanged. Criteria will
not be edited after observation, and a partial improvement is a failure.

## Sealed state

B24 TRAIN only. No 2026 data is acquired, opened or inferred. B24/B10 2025 stay
consumed and prohibited; TEST and CONFIRMATION stay `SEALED_UNOPENED`. Freeze
`cb5fe635…` is untouched and remains valid. No credential, account, order, Demo,
mainnet, capital, shadow or persistent process is used.

Both agents may replay this contract; a result is only cross-agent reproduced
once two independently written engines agree.
