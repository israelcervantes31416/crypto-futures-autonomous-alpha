# M03 Lineage-015 — conditional BTC partial cash-and-carry

Date frozen before price/rate acquisition: 2026-08-01

Status: `DEVELOPMENT_PREDECLARED`

Canonical DEVELOPMENT contract SHA-256:
`4e5da0fac4b7feaaa59cb2b90dbd61f408cb2ea73d8fdd053d768e7c4ffcd7ca`

## Mechanism

When BTC is in a slow bullish regime, hold $50,000 of spot BTC and short only
$25,000 of BTCUSDT perpetual. The portfolio retains roughly $25,000 net long BTC
exposure while the short receives positive funding and cuts directional
drawdown. The remaining $50,000 cash fully collateralizes the short in standard
USDⓈ-M cross margin; Portfolio Margin and Multi-Assets Mode are unnecessary.

This is neither a rescue of the failed long-perpetual Lineage-014 nor the closed
delta-neutral unconditional carry. It is a predeclared combination motivated by
their component diagnosis: express long beta in spot so it does not pay funding,
and use a smaller, overcollateralized futures short as both carry and hedge.

## Frozen data

- Binance official checksummed static archives only.
- DEVELOPMENT: BTCUSDT spot and USDⓈ-M perpetual hourly klines plus settled
  funding, `[2020-01-01, 2025-01-01)`. Calendar 2020 is signal warmup; score is
  2021–2024.
- All BTCUSDT 2025 observations are already consumed elsewhere and prohibited
  from scoring, tuning or economic evaluation. If a later human authorization
  opens 2026 SELECTION, 2025 may be acquired only as mechanical trailing
  200-day signal context: it contributes no PnL and cannot change the rule.
- All BTCUSDT 2026 price/rate observations are the new temporal SELECTION scope,
  `SEALED_UNACQUIRED`, and require explicit human authorization after a pass.
- The pre-replay selection-context policy fixes the scored interval to
  `[2026-01-01, 2026-07-01)` and force-flat boundary to 2026-06-30 23:00 UTC;
  it does not authorize acquisition.
  Policy SHA-256:
  `a041c303e5efb561cd106bcca63739b1ff796225dc44ce65be9b35e7c80cef0e`.
- TEST and CONFIRMATION remain sealed.

## One rule and execution

- At 01:00 UTC every Monday, use spot closes only through the preceding UTC day.
- ACTIVE iff the prior close exceeds its trailing 200-day SMA and the trailing
  50-day SMA exceeds the 200-day SMA; otherwise FLAT.
- On entry buy exactly $50,000 spot and short at most $25,000 perpetual in whole
  public quantity steps, never exceeding half the acquired spot base quantity.
- Quantities remain fixed until the next Monday exit signal. No compounding,
  rehedging, stop, parameter grid, leverage or alternate hedge ratio.
- Spot and futures wallets are pre-funded before entry, so both legs fill at the
  same hourly open with no transfer latency. Funding at 00:00 before the 01:00
  entry is excluded; later settlements through the exit boundary belong to the
  short.
- Force flat at `2024-12-31T23:00:00Z`.

## Costs, capacity and risk

- Baseline per spot delta: 10 bps fee + 2 bps slippage; per futures delta:
  4 bps fee + 1 bp slippage.
- Adverse: spot 10 bps fee + 10 bps slippage; futures 5 bps fee + 5 bps
  slippage.
- Each leg must be no more than 0.25% of the prior closed hour's quote volume;
  conservative scalable capital must respect both entry and exit.
- A pre-economic integrity abort found 14 absent spot hours in the official
  archive and zero futures gaps. The frozen corrective policy marks those
  nonsignal hours at the last published spot close with zero reported volume,
  rejects any missing daily signal close or futures hour, and permits no run of
  more than 24 missing hours. This policy was fixed before any PnL was emitted.
  Policy SHA-256:
  `9feeb2d71d8112a13bf1aac33602782a54e60a5c82f2e4eebbad989c200909c4`.
- Futures wallet starts every episode with fixed $50,000 reference cash. Mark the
  short at every hourly high, charge funding in event order and require
  equity/5%-maintenance buffer. Overall hourly equity combines spot and futures;
  episode PnL accumulates without changing later fixed sizing.

## Frozen floors

All must pass:

- baseline and adverse net PnL positive;
- fixed-capital annualized return at least 8% baseline and 6% adverse;
- baseline daily Sharpe at least 0.80, profit factor at least 1.15 and maximum
  drawdown no more than 20%;
- both chronological halves, at least 3/4 years and at least 9/16 quarters
  positive;
- at least three completed episodes and leave-best year positive;
- funding contribution positive and zero-funding PnL positive;
- one-week delayed signal remains positive in both halves after adverse costs;
- compared with the same $50,000 spot-only trend rule, candidate Sharpe is at
  least 0.10 higher and candidate drawdown is no more than 75% of benchmark;
- no capacity breach, scalable capital at least $5 million, minimum adverse
  futures maintenance buffer at least 10x, and ledger reconciliation below
  $0.01;
- a funding-sign inversion reduces candidate PnL by at least 80% of twice the
  observed positive funding contribution, confirming cashflow direction.

Failure closes this exact lineage without 2026. Passing freezes the system and
stops for explicit 2026 SELECTION authorization; it does not authorize Demo,
orders, credentials, TEST, CONFIRMATION or capital.

`independent_cross_agent_reproduction = PENDING`.

## Sources

- https://github.com/binance/binance-public-data
- https://developers.binance.com/en/docs/catalog
