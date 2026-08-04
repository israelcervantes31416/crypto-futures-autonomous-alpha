# M03 Lineage-006 — predeclared inverse coin-collateral carry

## Hypothesis and lineage boundary

The static linear spot/perpetual implementation failed its predeclared
cross-collateral sleeve solvency rule. An inverse perpetual short settled in the
same coin held as collateral can remove that structural price-rise mismatch:
for coin quantity `q`, inverse USD notional `N = q * P_entry`, and common mark
`P`, the coin collateral plus short PnL is `q * P_entry / P`, whose USD value is
constant before basis, funding and costs.

This is a new DEVELOPMENT lineage. It does not reuse the linear funding outcome
as evidence and does not read any consumed or sealed Binance split.

## Data contract fixed before acquisition

- Public Bybit V5 endpoints only: inverse funding history and inverse daily
  klines; no credentials or order endpoints.
- Period: `[2021-01-01, 2025-12-08)` UTC.
- Universe: `BTCUSD`, `ETHUSD`, `XRPUSD`. This is the complete set of currently
  trading Bybit inverse perpetuals whose base asset belongs to the prior neutral
  universe and whose published launch time is no later than 2021-01-01. The rule
  is availability-based, not performance-selected.
- Existing checksummed open DEVELOPMENT `BTCUSDT`, `ETHUSDT`, `XRPUSDT` spot
  daily klines provide the collateral USD marks.
- Large acquired arrays remain outside Git under
  `C:\Users\israe\TradingData\crypto-futures-autonomous-alpha`.

Official public documentation:

- https://bybit-exchange.github.io/docs/v5/market/history-fund-rate
- https://bybit-exchange.github.io/docs/v5/market/kline
- https://bybit-exchange.github.io/docs/v5/market/instrument

## Economic contract fixed before results

- $100,000 reference capital, three equal sleeves, all sleeve capital converted
  to its settlement coin; inverse short USD notional equals coin quantity times
  inverse entry price.
- No leverage rescue, forecast, symbol choice, rebalance or parameter search.
- Funding payment in coin is valued at the event-day inverse open; daily basis
  PnL marks coin collateral at spot open and inverse PnL at inverse open.
- Baseline transition friction: 18 bps of capital on entry and exit; adverse:
  25 bps. Positive-funding short receives funding.
- Controls: inverted funding sign and zero funding.
- Economic screen: positive baseline and adverse net PnL, both chronological
  halves positive, at least three positive calendar years, positive leave-best-
  symbol and leave-best-month PnL, maximum single-symbol profit share at most
  60%, and inverted-funding control negative.

## Risk contract fixed before results

- Stress the inverse short at each daily high while holding all settlement coin.
- Exclude positive funding; charge negative funding before the stress mark.
- Maintenance scenarios: `0.5%, 1%, 2%, 5%` of inverse USD notional converted at
  the stressed price.
- Core pass: every sleeve and the active aggregate retain positive coin equity
  and at least 1.50 maintenance buffer for every scenario through 2%.

Daily extrema are not event-time liquidation marks. A pass is conditional and
still requires clean venue replication, exact contract tiers, liquidity/capacity
and event-time hardening before any candidate freeze.

## Prohibited

No Binance endpoint, B10/B24 consumed VALIDATION reread, TEST, CONFIRMATION,
credential, Demo, mainnet order path, capital, persistent process, post-result
universe change or retuning.
