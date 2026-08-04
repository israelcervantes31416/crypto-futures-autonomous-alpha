# M03 lineage-005: unconditional cash-and-carry basis replay

Status: `DEVELOPMENT_REPLAY_PASS_OPERATIONAL_MARGIN_HARDENING_FAIL`

## Decision and hypothesis

Lineage-004 rejected lagged funding persistence because its time-permuted control
retained 89.1% of the apparent profit. That control suggests a different, simpler
hypothesis: unconditional positive perpetual carry may pay for a static
long-spot/short-perpetual hedge without forecasting funding.

This lineage uses exactly one strategy. It has no signal parameters, optimized
weights, symbol selection, or post-hoc exclusions. It enters each fixed symbol
slot on the first common day with spot, perpetual, and funding data and remains
hedged while all three are available.

## Open DEVELOPMENT contract

- Bybit public API only; no credential or order endpoint.
- UTC interval `[2021-01-01, 2025-12-08)`; no 2026 data is acquired.
- Fixed universe: BTC, ETH, SOL, XRP, DOGE, ADA, BNB, LINK, LTC, BCH / USDT.
- Existing settled-funding manifest SHA-256:
  `5164b7b02a07c1e57a1ce81e7ce876e77460d6863c95a1c1b9482b89922435bb`.
- New spot and linear-perpetual daily klines must be manifest-driven and
  checksummed outside Git.
- B10 VALIDATION is consumed and prohibited. B10 TEST and CONFIRMATION are sealed.

## Replay contract

- Reference capital: $100,000; ten fixed $10,000 slots with no reallocation.
- Entry: $5,000 spot long and $5,000 linear perpetual short at the same UTC daily
  open. Quantities remain fixed within an episode; there is no free rebalancing.
- Daily price PnL is marked from one UTC open to the next using those quantities.
- Settled funding during a held UTC day is credited to the short using that day's
  opening perpetual notional. This daily approximation must be replaced with
  event-time mark prices before any qualification.
- A missing common day closes the episode at that day's open; re-entry is allowed
  only after common data resumes. The final position is closed at the last open.
- Baseline pair transition cost: 18 bps of slot capital on entry and on exit
  (36 bps round trip). Adverse: 25 bps per transition (50 bps round trip).
- No leverage or capital reuse is credited.

## Required evidence and gates

- Net and adverse-cost PnL positive.
- Both chronological halves and at least 3/5 calendar years positive.
- Leave-best-symbol and leave-best-month PnL positive.
- Maximum profitable-symbol share at most 40%.
- Funding-sign inversion negative.
- Funding-zero ablation reported separately to expose basis-only PnL.
- Funding, price, and cost ledgers reconcile exactly at aggregate and symbol level.
- Report maximum adverse standalone perpetual mark-to-market relative to its
  initial $5,000 margin as a venue/liquidation-risk diagnostic.

A pass is only `DEVELOPMENT_REPLAY_PASS`. It authorizes event-time hardening and
operational risk work, never SELECTION, TEST, CONFIRMATION, or connectivity.

## Predeclared margin hardening addendum

The static replay passed economically but exposed standalone short-perpetual loss
greater than five times its initial margin. Before testing the following grid,
the operational selection rule is fixed:

- Reset both legs to equal base quantity and at most $5,000 notional per leg every
  7, 28, 90, or 365 active days.
- Mark short-leg adverse excursion against each day's perpetual high, not only
  daily opens.
- Charge 18 bps (25 bps adverse) on the gross notional actually traded during a
  rebalance, in addition to entry/exit costs.
- A schedule is feasible only if net/adverse PnL remain positive, both halves and
  at least 3/5 years remain positive, and maximum short-leg adverse excursion is
  at most 50% of the reset $5,000 margin.
- Choose the *longest* feasible interval. PnL does not choose the schedule.

This model assumes realized spot gains can replenish perpetual margin at each
scheduled reset. It remains non-operable until venue/account collateral rules,
transfer timing, maintenance margin, intraday event prices, and failure handling
are represented explicitly.
