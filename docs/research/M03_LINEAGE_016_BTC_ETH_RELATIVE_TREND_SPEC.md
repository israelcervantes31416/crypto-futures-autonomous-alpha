# M03 Lineage-016 — BTC/ETH relative trend

Date frozen before replay: 2026-08-01

Status: `DEVELOPMENT_FAIL_CLOSED`

Canonical DEVELOPMENT contract SHA-256:
`2b397823b85d737d775381f5dcecdf209a7a0dd33759e7190d1db1ebd4a6e3ac`

## Opinion and mechanism

The strongest next test is a liquid, capacity-rich relative-value mechanism,
not another carry variant or a fragile altcoin cross-section. BTC and ETH have
complete causal data, survive the whole sample and express persistent changes
in crypto leadership. A dollar-neutral pair can monetize those regimes without
requiring the market itself to rise.

At each Monday execution open, compute ETH/BTC from closes only through the
prior UTC day. Enter long ETH/short BTC when both the ratio and its 50-day SMA
are above its 200-day SMA. Enter long BTC/short ETH when both are below. Stay
flat when the two confirmations disagree. Each leg is 50% of fixed $100,000
reference capital, so target gross is 100% and target net is zero. Quantities
remain fixed until the state changes; there is no compounding, leverage, stop,
parameter grid or discretionary override.

## Data and execution

- Exact checksummed B24 TRAIN daily cache only, SHA-256
  `f4df986f0cbe971fe957f884f96631af7330c5b266361fb995d1f6357e127e22`.
- Calendar 2020 is causal warmup; score 2021-01-04 through the final flatten at
  the 2024-12-31 execution open. Only BTCUSDT and ETHUSDT are loaded.
- B24/B10 2025 are consumed and prohibited. Calendar 2026 remains
  `SEALED_UNACQUIRED` and requires later human authorization after a pass. TEST
  and CONFIRMATION remain sealed.
- Funding before a transition belongs to old quantity and funding after it to
  new quantity. Price PnL is execution-open to next execution-open.
- Baseline all-in cost is 10 bps per notional delta; adverse is 20 bps.
- Each delta must be at most 0.25% of the prior 28 completed days' median quote
  volume. Daily highs/lows stress both losing legs simultaneously against a 5%
  maintenance proxy. Missing live data fails closed.

## Immutable floors

All must pass: baseline/adverse PnL positive; annualized returns at least 8%/6%;
baseline daily Sharpe at least 0.80 and profit factor at least 1.10; maximum
drawdown at most 15%; both halves, at least 3/4 years and 10/16 quarters
positive; leave-best-year positive; zero-funding PnL positive; gross signal
inversion loses; a seven-day delayed signal stays positive in both halves after
adverse costs; no capacity breach and at least $5 million scalable capital;
minimum adverse margin buffer at least 5x; gross/net and component ledgers
reconcile below $0.01.

Failure closes this exact lineage without 2026. A pass freezes the candidate and
stops for explicit 2026 SELECTION authorization. No result may change this
contract.

`independent_cross_agent_reproduction = PENDING`.
