# M03 Lineage-006 — Binance static-archive DEVELOPMENT replication

## Purpose and phase

Replicate the inverse coin-collateral mechanism on its target venue without an
API, account, credential, order path or live environment. Use only Binance's
official static public market-data archive at `data.binance.vision`, documented
by `binance/binance-public-data`.

This is target-venue DEVELOPMENT engineering, not SELECTION. Acquire and inspect
only `[2021-01-01, 2025-01-01)`. Do not acquire Binance 2025 data; it remains a
potential clean venue/time evaluation requiring a later explicit human gate.

## Frozen before acquisition

- COIN-M perpetuals: `BTCUSD_PERP`, `ETHUSD_PERP`, `XRPUSD_PERP`.
- Spot collateral marks: `BTCUSDT`, `ETHUSDT`, `XRPUSDT`.
- Monthly official archives for 1d klines and COIN-M funding rates; require each
  archive's adjacent `.CHECKSUM` and verify SHA-256 before parsing.
- The official monthly COIN-M funding archive begins in 2022-07; this availability
  boundary was established from the archive index/schema before reading any
  performance. Klines start in 2021-01, and the common replay begins when all
  required funding/spot/inverse series overlap.
- All three symbols and all available months in the fixed interval are required;
  missing interior months, duplicate timestamps, non-finite values or schema
  drift fail closed.
- External root:
  `C:\Users\israe\TradingData\crypto-futures-autonomous-alpha\lineage_006_binance_cm_development_2021_2024`.
- Only compact manifests/hashes/results enter Git; ZIP/CSV/NPZ remain external.

## Unchanged economic and risk contract

Reuse Lineage006 v2 without performance tuning: equal sleeves, coin collateral,
short inverse notional, 18/25 bps transition friction, 25/50 bps funding-sweep
friction, funding inversion and zero-funding controls, and the same economic
floors. Reuse the 0.5/1/2/5% maintenance stress grid and 1.50 buffer floor.

Capacity uses daily spot quote volume and COIN-M quote notional inferred from
contract volume and the documented contract size; if contract size cannot be
established from an authorized static source, capacity remains unresolved rather
than guessed.

## Interpretation

A fail closes or redesigns the target-venue implementation without consulting
the unacquired 2025 partition. A pass may support freezing a candidate and asking
for one explicit 2025 SELECTION authorization, but does not open it.

Official source:

- https://github.com/binance/binance-public-data/blob/master/README.md
- https://data.binance.vision/

No REST/WebSocket call to Binance, TEST, CONFIRMATION, credential, Demo, mainnet
operation, order, capital or persistent process is authorized.
