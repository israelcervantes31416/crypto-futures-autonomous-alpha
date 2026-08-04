# M03 Lineage-007 — reliability and operational-receipt stress

## Purpose and immutability

Falsify the already-frozen Lineage-007 candidate against temporal concentration
and plausible funding-receipt failures before recommending a 2025 SELECTION. This
diagnostic cannot change the signal, candidate, universe, weights, costs, floors,
seeds or freeze. It uses only the checksummed 2021–2024 DEVELOPMENT ledger.

Authoritative immutable inputs:

- candidate result SHA-256
  `7310617854ffd01e2ca91ae7ab6d417544ac7d317a5eb9f90f4e670dba86bcaf`;
- ledger SHA-256
  `1aa4e13700abb8f541c86c4d9c30986329168bf0bd980c77d13e706b43d327df`;
- freeze canonical SHA-256
  `5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433`.

Binance 2025, B24/B10 TEST and CONFIRMATION remain sealed. No network request,
credential, account/order endpoint, Demo, capital or persistent process is
permitted by this diagnostic.

## Fixed diagnostics before execution

Aggregate the three fixed symbol sleeves by UTC day after verifying the candidate,
ledger and freeze hashes and exact component reconciliation.

1. **Post-2021 survival:** net PnL from 2022–2024 must remain positive.
2. **Extreme-day concentration:** total net PnL after deleting the five best UTC
   days must remain positive.
3. **Receipt haircut:** retain all negative funding liabilities and all original
   mark, sweep and transition costs, but recognize only 50% of every positive
   funding receipt. Stressed net PnL must remain positive.
4. **Venue-wide receipt outage:** for every contiguous 14-day window, remove all
   positive funding receipts inside the window while retaining negative funding
   and every original cost. The worst window must leave total net PnL positive.
5. **Rolling-year stability:** for all 365-day rolling windows, the minimum PnL
   must exceed `-$2,000` on `$100,000`, and at least 75% of windows must be
   positive.
6. **Circular block bootstrap:** aggregate daily realized net cash flows, sample
   20,000 fixed-seed (`20260801`) 365-day paths in circular 28-day blocks, and
   require probability of positive PnL at least 80% plus fifth percentile above
   `-$2,000`. This is a dependence-aware cash-flow diagnostic, not a synthetic
   causal replay or evidence from a new market regime.

All diagnostics must pass. No scenario selection, threshold search or parameter
repair is allowed after results.

## Decision rule

- `PASS`: preserve the freeze unchanged and retain
  `AWAITING_SELECTION_AUTHORIZATION`; this does not promote the candidate.
- `NO_PASS`: do not request/open 2025, do not retune Lineage-007, preserve the
  evidence and redirect DEVELOPMENT to a clean lineage.

`independent_cross_agent_reproduction = PENDING` regardless of outcome.
