# M03 Lineage-006 — public Binance funding supplement

## Decision and fixed scope

The previous `BLOCKED_BY_DATA` was caused by defects in Binance's official static
monthly funding archives, not by a sealed split. A public historical market-data
GET without authentication, account state or order capability is authorized
DEVELOPMENT acquisition under M03. It is not operational mainnet use.

Before reading the endpoint response, fix:

- endpoint: `GET https://dapi.binance.com/dapi/v1/fundingRate` only;
- symbols: `BTCUSD_PERP`, `ETHUSD_PERP`, `XRPUSD_PERP` only;
- requested interval: `[2021-01-01T00:00:00Z, 2025-01-01T00:00:00Z)`;
- pagination: chronological, `limit=1000`, next `startTime=last fundingTime+1`;
- no 2025 observation, credential, account, websocket, order or other endpoint;
- normalized NPZ data and a manifest remain outside Git under
  `C:\Users\israe\TradingData\crypto-futures-autonomous-alpha`.

Each funding-rate series must be finite, strictly ordered, unique, inside the
fixed interval and have no interior gap above eight hours plus one second of
exchange timestamp jitter. Binance may return an
empty historical `markPrice`; preserve it as missing diagnostic metadata because
it is not used by the frozen cash-flow equation. Every timestamp shared with the
checksummed static archive must have the same rate within `1e-12`; disagreement
fails closed. Raw response-page SHA-256 values and request bounds are retained in
the external manifest.

## Replay contract

The target-venue replay keeps the previously declared Lineage-006 v2 economics:
equal sleeves, coin collateral, short inverse perpetual, 18/25 bps transition
friction, 25/50 bps funding-sweep friction, funding inversion and zero-funding
controls, and the 0.5/1/2/5% maintenance grid with a 1.50 core buffer floor.

To avoid changing the frozen target comparison after discovering the archive
defect, the authoritative replay remains `[2022-07-01, 2025-01-01)`, the start
fixed by the static-archive specification. The earlier 2021–H1 2022 endpoint
rows are acquired for source-integrity checks but are not scored. No parameter,
symbol, floor or horizon may be changed after observing Binance PnL.

Capacity is evaluated separately with daily spot quote turnover and exact COIN-M
contract face values. A positive economic replay cannot qualify the candidate if
unconditional capacity, exact tiered liquidation or operational-exit evidence is
still missing.

Passing DEVELOPMENT may justify a freeze proposal; it does not open 2025,
SELECTION, TEST, CONFIRMATION, Demo, credentials, orders or capital.

Official endpoint index:

- https://developers.binance.com/en/docs/llms.txt
