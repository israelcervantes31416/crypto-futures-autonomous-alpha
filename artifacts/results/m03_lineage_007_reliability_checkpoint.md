# M03 checkpoint — Lineage-007 reliability stress

Status: `PASS_RETAIN_AWAITING_SELECTION_AUTHORIZATION`

## Hypothesis and decision

The frozen candidate should not depend on 2021, a handful of exceptional days or
perfect receipt of positive funding. A fixed DEVELOPMENT diagnostic tested those
failure modes without changing the candidate or selecting a scenario. All eight
predeclared checks passed, so the freeze remains current and eligible for one
human-authorized SELECTION. This is not promotion or confirmation.

## Evidence

- Immutable candidate SHA:
  `7310617854ffd01e2ca91ae7ab6d417544ac7d317a5eb9f90f4e670dba86bcaf`.
- Immutable ledger SHA:
  `1aa4e13700abb8f541c86c4d9c30986329168bf0bd980c77d13e706b43d327df`.
- Reliability result SHA:
  `1640eeb4549fa985fee2d1afb35fadf963df6d318048208927fff080f698e96f`.
- 2022–2024 net PnL: +$14,435.
- Net after deleting the five best UTC days: +$31,713.
- Net recognizing only 50% of positive funding receipts while retaining every
  liability and cost: +$14,971.
- Net after the worst contiguous 14-day positive-receipt outage: +$29,670
  (`2021-02-08` through `2021-02-21`).
- 1,097 rolling 365-day windows: minimum -$573 (`2022-06-11` through
  `2023-06-10`), 84.0% positive.
- Circular 28-day block bootstrap, 20,000 fixed-seed one-year paths: 99.835%
  positive; q05 +$2,561, median +$7,987, q95 +$16,005.

## Opinion, criticism and hidden risks

The candidate is materially less fragile than the raw 2021 concentration implied:
later years, extreme-day deletion and severe receipt failures all preserve a
large positive net. This is the strongest DEVELOPMENT evidence in the project.

It is not proof of persistent alpha. The bootstrap resamples observed regimes and
therefore assumes more stationarity than a real future year. A negative realized
365-day window exists, three correlated sleeves still share one carry mechanism,
and exact historical tiers, ADL, venue failure and emergency exits remain partly
unobserved. Independent cross-agent reproduction remains `PENDING`.

## Autonomous actions and gates

- Predeclared the diagnostic before computing its new stress results.
- Added a deterministic evaluator and synthetic failure tests.
- Verified candidate, ledger and freeze hashes before evaluation.
- Opened no sealed data and used no network, credentials, account/order endpoint,
  Demo, capital or persistent process.
- Preserved freeze
  `5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433`
  unchanged.

The highest-value next decision is human authorization or rejection of exactly
one [[Selection 2025]] opening under the existing freeze. Clean DEVELOPMENT can
continue independently while that gate remains closed.

Related: [[Lineage 007 - Funding Hysteresis]], [[Risks]], [[Splits and Gates]].
