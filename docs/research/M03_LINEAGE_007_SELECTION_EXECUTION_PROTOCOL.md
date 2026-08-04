# M03 Lineage-007 — one-shot 2025 SELECTION execution protocol

## Authority and decision

Human authorization is recorded at
`artifacts/authorizations/m03_lineage_007_selection_2025_authorization.md`, SHA-256
`5501acbcd9d4da3f3c41807767f32d3378b7833434ad30befb3090ceef5c86ea`.
Before observing 2025, Codex chose the clean SELECTION as the highest-value next
action. The canonical freeze remains
`5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433`.

This protocol is a data adapter and one-shot orchestrator for the already-frozen
economic evaluator. It cannot modify candidate, signal, parameters, symbols,
weights, costs, floors, seeds or frozen code.

## Exact data opening

Acquire once from official public sources:

- monthly 2025 spot 1d klines for BTCUSDT, ETHUSDT and XRPUSDT;
- monthly 2025 COIN-M 1d klines for BTCUSD_PERP, ETHUSD_PERP and XRPUSD_PERP;
- monthly 2025 COIN-M static funding archives for integrity cross-checking;
- one daily spot and COIN-M kline for `2026-01-01`, used only as the non-scored
  exit boundary;
- public `GET /dapi/v1/fundingRate` rows in
  `[2025-01-01T00:00:00Z, 2026-01-01T00:00:00Z)`.

Every static ZIP requires its adjacent `.CHECKSUM`. Spot timestamps from 2025
onward are normalized from documented microseconds to milliseconds; COIN-M and
funding timestamps remain milliseconds. The adapter requires exactly 365 scored
days plus one boundary, strict funding ordering/completeness and exact agreement
for every available static/API funding row. No imputation is allowed.

The 28 warmup days come only from the existing checksummed 2021–2024 DEVELOPMENT
manifests. The candidate resets FLAT at the score boundary.

## One-shot controls

Before the first data request require:

- clean Git worktree at an explicitly supplied pre-opening commit;
- exact freeze rebuild and every frozen allowlist hash;
- exact authorization hash;
- absent canonical data root, result and consumed record;
- no previous or partial selection opening.

Canonical outputs:

- external data root:
  `C:\Users\israe\TradingData\crypto-futures-autonomous-alpha\lineage_007_selection_2025`;
- result: `artifacts/results/m03_lineage_007_selection_2025.json`;
- consumed record:
  `artifacts/freezes/m03_lineage_007_selection_2025_consumed.json`.

After acquisition, call only
`alpha_engine.lineage_007_selection_contract.evaluate_selection`. Write the
result and consumed record once. Their existence permanently blocks a rerun.

## Decision

- Pass all frozen floors: preserve evidence and stop at
  `AWAITING_CONFIRMATION_AUTHORIZATION`.
- Fail any floor or data-integrity requirement after opening: consume 2025, close
  Lineage-007 without retuning and continue only with clean DEVELOPMENT.

TEST, CONFIRMATION, credentials, accounts, orders, Demo, operational mainnet,
capital, shadow, persistent processes and destructive actions remain excluded.
