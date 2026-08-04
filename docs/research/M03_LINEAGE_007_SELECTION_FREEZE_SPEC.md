# M03 Lineage-007 — 2025 SELECTION freeze contract

## Candidate

Freeze the unique `M03-LINEAGE-007-CAUSAL-FUNDING-HYSTERESIS` candidate exactly
as implemented and tested. No scenario from the robustness grid replaces it.

- Symbols: `BTCUSD_PERP`, `ETHUSD_PERP`, `XRPUSD_PERP`, equal fixed sleeves.
- Signal: previous 28 complete UTC days; enter above 72 bps, exit at/below 36
  bps; no capital redistribution.
- Costs: 18 bps per transition and 25 bps funding sweep baseline; 25/50 bps
  adverse.
- DEVELOPMENT result SHA-256:
  `7310617854ffd01e2ca91ae7ab6d417544ac7d317a5eb9f90f4e670dba86bcaf`.
- Robustness result SHA-256:
  `7794ad281534de15a2b1e58c0fc60ff80093a66d3e86cc96817570f7034efba1`.

The machine-readable freeze records every code/spec/result hash and is the sole
authority for an eventual one-time evaluation.

## Sealed data scope

Do not acquire or inspect this scope without explicit human authorization:

- Binance official checksummed spot 1d klines for BTCUSDT/ETHUSDT/XRPUSDT in
  `[2025-01-01, 2026-01-01)`;
- Binance official checksummed COIN-M 1d klines for the three perpetuals in the
  same interval;
- public read-only `GET /dapi/v1/fundingRate` for those perpetuals in
  `[2025-01-01, 2026-01-01)`;
- exactly the spot/inverse `open` at `2026-01-01T00:00:00Z` as a non-scored exit
  boundary. No 2026 funding, high, volume or return may enter the result.

The 28 warmup days ending before 2025 are already-open DEVELOPMENT data. They may
form the signal but cannot contribute PnL. The candidate resets flat at
`2025-01-01T00:00:00Z`; any immediate entry pays transition cost.

All requested archives require official adjacent SHA-256 checksums. The funding
endpoint must be strictly ordered, complete to eight hours plus one second jitter
and cross-checked against all available static funding rows. Missing or conflicting
data fails closed; no imputation is allowed.

## One-time decision

The frozen evaluator in `alpha_engine/lineage_007_selection_contract.py` is the
economic authority. Candidate, code allowlist, signal, costs, floors, symbols,
capital, reset rule and evaluator cannot change after any 2025 observation.

If all frozen floors pass, preserve the evidence and stop at
`AWAITING_CONFIRMATION_AUTHORIZATION`. If any floor fails, consume 2025, close
this candidate without retuning and continue DEVELOPMENT on clean information.

Authorization would not include TEST, CONFIRMATION, credentials, account/order
endpoints, Demo, capital, shadow, persistent processes or any destructive action.
