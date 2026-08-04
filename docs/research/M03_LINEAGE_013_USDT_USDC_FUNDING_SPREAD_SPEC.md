# M03 Lineage-013 — same-venue USDT/USDC funding spread

Date frozen before rate or price acquisition: 2026-08-01

Status: `CLOSED_DEVELOPMENT_FAIL`

Canonical DEVELOPMENT contract SHA-256:
`5b2052f7f35e1d9805e552084fad6df130bf9faec8aa6d9c151291cbd83d6a63`

## Hypothesis and architecture

Collateral demand can create a persistent funding difference between Binance
USDT- and USDC-margined perpetuals on the same underlying. Longing the lower-rate
contract and shorting the higher-rate contract in equal base quantity targets
that spread while removing first-order BTC/ETH direction. Both contracts are
USDⓈ-M products and can share margin only in Multi-Assets Mode; Portfolio Margin,
spot borrowing, cross-venue transfers and underlying inventory are unnecessary.

This differs from the closed Binance–Bybit funding-difference screen: it uses one
venue, same-asset contract pairs, netted execution and no cross-venue basis/leg
risk. The shorter history and Multi-Assets dependency are explicit costs.

## Frozen data boundary

- DEVELOPMENT: official checksummed monthly Binance static archives only,
  `[2024-01-01, 2026-01-01)`.
- Contract pairs: `BTCUSDT/BTCUSDC` and `ETHUSDT/ETHUSDC` only.
- Inputs: hourly USDⓈ-M klines, funding-rate archives and hourly `USDCUSDT` spot
  klines for collateral/cashflow conversion.
- All 2026 rates and prices are a predeclared temporal SELECTION holdout,
  `SEALED_UNACQUIRED`, requiring explicit human authorization after a DEVELOPMENT
  pass. Directory names already enumerated are metadata, not economic evidence.
- B24/B10/B33 consumed splits, TEST and CONFIRMATION remain prohibited.

## One candidate, no search

Each asset receives a fixed $50,000 sleeve; each leg receives at most $25,000 so
total gross cannot exceed reference capital of $100,000.

At every common funding settlement:

1. compute the simple mean `USDT rate - USDC rate` over the 21 completed common
   events including the event just settled;
2. if flat and its absolute value is at least 1 bp per event, schedule long the
   lower-rate contract and short the higher-rate contract;
3. fill both legs at the next exact hourly open, in equal base quantity rounded
   down to both contracts' public quantity steps;
4. hold at least 21 common funding events; then exit when absolute mean falls
   below 0.5 bp or changes sign;
5. a sign change may reverse at the same scheduled hourly open, but costs apply
   to the full actual position delta;
6. force all positions flat at `2025-12-31T23:00:00Z`.

Funding at the decision settlement belongs to the old/flat position; the new
position can receive only later settlements. Missing common events, exact fill
bars, FX conversion or live marks fail closed. Future rates, current fill-hour
volume and asynchronous leg fills are prohibited.

## Accounting, costs and margin

- Linear PnL is quantity times price change in each quote asset. USDC cashflows
  convert to USDT at the contemporaneous causal `USDCUSDT` price.
- Baseline per dollar of futures delta: 4 bps taker fee plus 1 bp slippage.
- Adverse per delta: 5 bps fee plus 5 bps slippage.
- Acquiring and later disposing initial USDC collateral costs 2 bps per
  conversion baseline and 5 bps adverse on the fixed $50,000 allocation.
- No compounding or leverage. Baseline collateral factors are USDT 100%, USDC
  99.5%; adverse are USDT 98%, USDC 95%.
- Conservative maintenance is 5% of combined gross notional. Require hourly
  equity/maintenance marks, including a separate instantaneous 5% USDC depeg
  buffer diagnostic.
- Every futures delta must be at most 0.5% of the prior closed hour's quote
  volume on both contracts; scalable capital is the smallest bound.

## Immutable DEVELOPMENT floors

All must pass:

- baseline and adverse net PnL positive;
- fixed-capital annualized return at least 5% baseline and 3% adverse;
- daily Sharpe at least 1.0, profit factor at least 1.20 and maximum drawdown no
  more than 5%;
- both 2024 and 2025, both asset sleeves and both chronological halves positive;
- at least 15 of 24 months positive;
- at least four completed campaigns and leave-best campaign remains positive;
- no asset contributes more than 70% of positive asset PnL;
- funding is positive and zero-funding net PnL is negative;
- exact direction inversion loses before costs;
- one extra day of signal delay remains positive in both halves under adverse
  costs;
- no capacity breach and conservative scalable capital at least $1 million;
- minimum adverse maintenance buffer and 5% USDC-depeg buffer at least 10x;
- ledger reconciliation below $0.01 and all data valid.

Failure closes the lineage without reading 2026 or changing Demo state. Passing
freezes the candidate and then permits a reversible Binance Demo Multi-Assets
Mode integration check under the user's existing Demo authorization; it still
does not authorize orders, production credentials, TEST or CONFIRMATION.

The frozen DEVELOPMENT evaluation failed and the lineage is closed. No 2026
economic data was acquired and Demo state was not changed. See
`artifacts/results/m03_lineage_013_funding_spread_checkpoint.md`.

## Independent reproduction

`independent_cross_agent_reproduction = PENDING`.

## Sources

- https://github.com/binance/binance-public-data
- https://github.com/binance/binance-futures-connector-python/blob/main/binance/um_futures/account.py
- https://bin.bnbstatic.com/static/cms/cg08ou2ak0tn7mcplvfg/file/53197b612332da02c20b5b7d19b81ff53ee5f4938c6330c72a30a1ca4f91049f.pdf
