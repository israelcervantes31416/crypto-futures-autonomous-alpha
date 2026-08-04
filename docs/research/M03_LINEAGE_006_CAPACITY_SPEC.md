# M03 Lineage-006 — predeclared Bybit capacity screen

Use only the already checksummed daily spot and inverse candles. For a $100,000
reference portfolio split equally across BTCUSD, ETHUSD and XRPUSD, compare each
spot acquisition and inverse short notional with the corresponding daily quote
turnover. Compare each absolute funding sweep with spot quote turnover.

The screen passes only if every symbol satisfies all fixed floors:

- 95th-percentile entry participation ≤ 1% of daily quote liquidity;
- worst observed entry participation ≤ 5%;
- 99th-percentile funding-sweep participation ≤ 0.1%;
- worst observed funding-sweep participation ≤ 1%.

No symbol, date or capital tuning follows the result. The conservative capacity
estimate scales the weakest symbol to 1% participation at its 95th percentile.
Daily turnover cannot prove order-book depth, slippage or Binance capacity; a
pass is only a DEVELOPMENT screen and does not authorize a freeze.
