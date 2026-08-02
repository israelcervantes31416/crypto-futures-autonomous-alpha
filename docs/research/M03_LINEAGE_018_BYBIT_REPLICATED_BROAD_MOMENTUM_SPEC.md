# M03 Lineage-018 — Bybit-replicated broad momentum

Date frozen before hourly acquisition: 2026-08-01

Status: `DEVELOPMENT_OPERATIONAL_FALSIFICATION_PREDECLARED`

Canonical hourly DEVELOPMENT contract SHA-256:
`bcb9e6639452771b279e53bea54ec4db41c2e774135620a3021b7be93b70f020`

## Decision and provenance

The exact M02 7-day/14-day/2×2 momentum sleeve was reproduced unchanged on
independent Bybit DEVELOPMENT and returned +$27,074, PF 1.55, 7.15% drawdown and
4/4 positive years. That is new external evidence, but the first half was only
+$991 and one symbol supplied 40.5% of net PnL.

A bounded 12-configuration Bybit screen crossed lookback {7,14,28}, hold {7,14}
and legs per side {2,4}. It selected 7/14/4 for breadth rather than raw
in-sample maximization: +$29,956, PF 1.80, 4.89% drawdown, both halves, 4/4 years,
9/16 quarters, leave-best-symbol +$18,910 and no capacity breach under the
daily-volume proxy. The candidate is explicitly optimized in DEVELOPMENT; no
2025 Binance result, TEST or CONFIRMATION was read or used.

## Frozen operational replay

- Acquire only Bybit public linear-perpetual 1h klines for the ten fixed symbols,
  `[2021-12-01, 2025-12-08)`, with an atomic external manifest. Existing public
  event funding is checksum-verified and reused.
- At each day 01:00 UTC, rank seven-day returns using closes only through the
  prior UTC day. A new daily cohort longs four winners and shorts four losers.
- Each cohort receives `0.50 / 14` gross reference capital, equal across eight
  legs, and holds fixed quantity exactly 14 days. Cohorts may overlap; total
  intended gross is 50%, target net is zero and profits are never reinvested.
- Entry is delayed one hour after the information boundary. Fills use the actual
  01:00 hourly open and volume. Ex-ante size is bounded by 0.25% of the trailing
  20 observations' 10th-percentile 01:00 volume; realized participation cannot
  exceed 2%.
- Funding is valued at the event-hour open: entry-day events after 01:00,
  interior events and exit-day events through 01:00 belong to the cohort.
- Baseline cost: 5.5 bps fee, 1 bp half-spread, 1.5 bps slippage and impact
  coefficient 1. Adverse: 6/2/3 bps and coefficient 2.

## Immutable floors and controls

All must pass: positive baseline/adverse PnL; annualized return at least 5%/3%;
daily Sharpe at least 0.80, PF at least 1.20 and drawdown at most 10%; both
halves, at least 3/4 years and 9/16 quarters positive; at least 1,000 campaigns;
leave-best-year/symbol positive and max positive-symbol share at most 40%;
zero-funding retains at least 70%; exact reversal loses before costs; an extra
one-day signal delay remains positive in both halves under adverse costs; no
capacity breach, scalable capital at least $1 million; adverse margin buffer at
least 10x; and ledgers reconcile below $0.01. Halving every observed execution
hour's volume must remain net positive without a breach.

Failure closes the new lineage. A pass freezes one candidate and stops before
acquiring Binance 2026 for explicit human SELECTION authorization. TEST,
CONFIRMATION, Demo, credentials, orders, persistent processes and capital remain
outside scope.

`independent_cross_agent_reproduction = PENDING`.

## Sources

- https://www.nber.org/papers/w25882
- https://bybit-exchange.github.io/docs/v5/market/kline
