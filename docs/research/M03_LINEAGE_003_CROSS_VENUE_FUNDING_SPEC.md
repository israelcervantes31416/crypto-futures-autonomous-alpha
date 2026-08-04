# M03 lineage-003 — cross-venue funding persistence screen

Status: `CLOSED_DEVELOPMENT_SCREEN_NO_PASS`

## Decision

Lineage-002 and all correlated quality-trend variants are closed. Lineage-003 tests a structurally different mechanism before any new execution architecture is built.

## Economic hypothesis

Daily Binance–Bybit perpetual funding differentials may persist long enough to support a delta-neutral pair: long the lower-funding venue and short the higher-funding venue. The PnL source must be realized next-day funding spread, not crypto direction. Same-day realized funding may never choose the position.

This first screen is deliberately cheap. It ignores basis PnL and asks whether lagged funding-spread persistence can clear conservative two-venue switching costs. If funding carry itself is insufficient, price/basis data and a full pair replay have negative expected value and the lineage closes.

## Data contract before acquisition

- Source: Bybit V5 public market endpoint `/v5/market/funding/history`; no credentials and no order endpoint.
- Official documentation: `https://bybit-exchange.github.io/docs/v5/market/history-fund-rate`.
- Product: linear USDT perpetuals.
- DEVELOPMENT interval: `[2021-01-01, 2025-12-08)` UTC only.
- Symbols: `BTCUSDT`, `ETHUSDT`, `SOLUSDT`, `XRPUSDT`, `DOGEUSDT`, `ADAUSDT`, `BNBUSDT`, `LINKUSDT`, `LTCUSDT`, `BCHUSDT`.
- Binance comparison: existing open B24 TRAIN plus B10 TRAIN daily caches only.
- B10 VALIDATION is consumed and prohibited. B10 TEST/CONFIRMATION is sealed and unavailable.
- No 2026 Bybit data is acquired in this screen. A clean holdout will be declared only if DEVELOPMENT survives.
- Large data stays outside Git under `C:\Users\israe\TradingData\crypto-futures-autonomous-alpha\lineage_003_bybit_funding` with SHA-256 manifest routing.

## Bounded screen

- Aggregate settled Bybit funding by UTC day.
- Align only exact common symbol-days with the open Binance daily caches.
- Position for day `t` uses only the sign and magnitude of funding differential through `t-1`.
- Evaluate a small predeclared grid: signal lookbacks `{1, 3, 7}` days, minimum holds `{1, 3, 7}` days, and entry thresholds `{0, 2, 5}` bps/day; no optimized weights.
- Baseline switching cost: 18 bps to enter or exit the two-venue pair, 36 bps for a side flip. Adverse costs: 25/50 bps.
- Reference capital: $100,000 split into ten fixed $10,000 symbol slots; each active slot is a gross pair with 50% notional per venue. Unused slots remain cash and no leverage is assumed.
- Report coverage, gross funding, switching cost, net funding-only PnL, turnover, temporal halves, years, symbols, and leave-best period/symbol.
- Negative controls: invert the lagged differential and time-permute each symbol with a fixed seed.

## Kill criteria

Close the lineage without acquiring price/premium data if no broad parameter neighborhood is net positive at baseline costs, if the best result depends on one symbol/year, if lag inversion is similarly profitable, or if adverse costs erase the result.

## Promotion from screen

Only a broad, causal, diversified funding-only result may justify acquiring synchronized mark/premium/execution data and modeling basis risk, leg risk, venue failure, margin fragmentation, partial fills, and transfer constraints. This screen cannot produce a production candidate or authorize a sealed split.
