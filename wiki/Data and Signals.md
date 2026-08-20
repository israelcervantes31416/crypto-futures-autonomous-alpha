---
id: data-and-signals
type: data-synthesis
status: active
updated: 2026-08-07
sources:
  - DATA_CATALOG.json
  - wiki/Datasets.md
  - artifacts/results/g006_batch.json
  - artifacts/results/g007_batch_two.json
---

# Data and Signals

`DATA_CATALOG.json` is the authority for paths, windows, splits and checksums. This page records the
difference between possession and economic exploitation.

| Information | State | Actual economic use / gap |
|---|---|---|
| Daily OHLCV, frozen 40 and causal 396-name universe | **ECONOMICALLY_TESTED** | Momentum/state holds, breadth, dispersion, liquidity and universe rules tested; composition bias remains material. |
| 15m OHLCV, trades/count and taker flow | **ECONOMICALLY_TESTED** | Flow, cascades, barriers and passive-fill proxy tested; measured edge too small relative to cost. |
| Funding | **ECONOMICALLY_TESTED** | Realized total-return carry tested and rejected on net/tail economy. |
| Premium/basis | **ECONOMICALLY_TESTED** | G007 basis level/change and clamp gap produced no survivor. |
| Book depth / book ticker | **PARTIALLY_USED** | Cost/capacity measured for specific symbols, sizes and historical conditions; not universal and not a queue model. |
| Open interest and long/short positioning | **ECONOMICALLY_TESTED** | G017 daily participation and G026 intraday six-hour hazard both failed incremental economy; reopening needs different participant information, not another estimator. |
| Direct liquidations | **HISTORICAL DEVELOPMENT TESTED / FORWARD OPERATING** | 2023 COIN-M tape produced material G021B post-event contribution; post-seal archive is absent, so G025A records merged UM/CM `forceOrder` prospectively. No resolved forward economy yet. |
| Cross-exchange lead/lag | **ECONOMICALLY_TESTED AT DAILY AND 5M SPOT** | G018 daily Coinbase was weak; G023 five-minute cash participation selected no OOS. Signed derivatives aggression and historical external L2 remain absent. |
| Coinbase spot daily/5m price-volume | **ACQUIRED / ECONOMICALLY_TESTED** | G018 found weak daily information; G023 intraday cash rejection/confirmation stayed FLAT while a stale control traded, so this exact representation is closed. |
| Continuous L2, queue and resilience | **NOT ACQUIRED** | Needed to reopen passive execution honestly; current depth sample cannot identify queue fills. |
| Listings/delistings and point-in-time breadth | **ECONOMICALLY_TESTED** | Survivorship controls and delistings preserved; more tickers did not produce independent breadth. |
| Forward post-seal market store and ledger | **ACQUIRED / IN USE** | Prospective pipeline evidence; no settled L035 PnL yet. |

Never infer `USED` from a column or file. Before acquisition or evaluation, resolve the split through
[[Splits and Gates]] and register active data in `DATA_CATALOG.json`.
