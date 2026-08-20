---
id: precursor-data-assets
type: dataset-router
status: archived-canonical
updated: 2026-08-20
sources:
  - DATA_CATALOG.json
  - artifacts/data_migration
---

# Data Assets

`DATA_CATALOG.json` is the path/window/checksum authority. Reusable downloads resolve through
`TRADING_DATA_ROOT/Downloaded`; project-local derivatives and forward evidence remain outside the
Git archive where declared.

Material classes include Binance/Bybit daily and intraday OHLCV, funding, premium/basis, OI and
positioning, B33's ten-symbol 5m panels, Coinbase daily/5m spot, bookTicker/depth samples,
point-in-time listings/delistings, 2023 COIN-M forced-liquidation events, broad G021B panels, and
post-seal shadow data.

Important limits:

- B33 CONFIRMATION and sealed 2026H1 were not opened.
- G021B has only 127 DEVELOPMENT days; no post-seal historical archive existed.
- G025A is prospective receive-time evidence, not a historical backfill.
- Book depth supports named symbols/sizes/conditions only; it is not continuous L2 or queue data.
- The local forward ledger includes exact Demo account metadata and remains outside new commits.
- Data possession does not imply economic use; consult [[Data and Signals]].
