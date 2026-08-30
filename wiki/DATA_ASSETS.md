---
id: precursor-data-assets
type: dataset-router
status: archived-canonical
updated: 2026-08-29
sources:
  - DATA_CATALOG.json
  - artifacts/data_migration
  - GlobalKnowledge/20_CROSS_REPO_AUDITS/Repo_02_Crypto_Futures_Autonomous_Alpha (AF-0015)
---

# Data Assets

`DATA_CATALOG.json` is the path/window/checksum authority. Reusable downloads resolve through
`TRADING_DATA_ROOT/Downloaded`; project-local derivatives and forward evidence remain outside the
Git archive where declared.

Material classes include Binance/Bybit daily and intraday OHLCV, funding, premium/basis, OI and
positioning, B33's ten-symbol 5m panels, Coinbase daily/5m spot, bookTicker/depth samples,
point-in-time listings/delistings, 2023 COIN-M forced-liquidation events, and post-seal shadow
data.

Important limits:

- B33 CONFIRMATION and sealed 2026H1 were not opened.
- G021B has only 127 DEVELOPMENT days; no post-seal historical archive existed.
- **G021B's broad 33-market corpus no longer exists on disk (corrected 2026-08-29).** The G021B
  result cited throughout this wiki (45 trades, 127 DEVELOPMENT days) was computed against a
  33-symbol COIN-M/USD-M availability panel that `DATA_CATALOG.json` still lists by path, but the
  live `TRADING_DATA_ROOT` no longer resolves it — verified against the AF-0015 canonical re-audit
  (`GlobalKnowledge/20_CROSS_REPO_AUDITS/Repo_02_Crypto_Futures_Autonomous_Alpha/`). What survives
  under `Downloaded/Binance/futures_cm/liquidationSnapshot/event/normalized_csv` is **`BTCUSD_PERP`
  only**: 472 files, 37,055 unique events, through 2024-10-14. Binance still publishes no USD-M
  liquidation tape at all. The G021B result is preserved as a **HISTORICAL, non-reproducible**
  finding (`artifacts/results/g021b_broad_forced_flow.json`); do not propose reusing "the G021B
  panels" as an available acquisition target — re-acquisition from a 33-market universe is not
  currently possible from this data root.
- G025A is prospective receive-time evidence, not a historical backfill.
- Book depth supports named symbols/sizes/conditions only; it is not continuous L2 or queue data.
- The local forward ledger includes exact Demo account metadata and remains outside new commits.
- Data possession does not imply economic use; consult [[Data and Signals]].
