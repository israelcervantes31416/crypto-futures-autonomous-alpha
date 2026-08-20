---
id: precursor-capability-transfer
type: transfer-audit
status: archived-canonical
updated: 2026-08-20
sources:
  - runtime
  - alpha_engine
  - tools
  - ../btc-futures-autonomous-alpha/btc_alpha
---

# Capability Transfer Audit

| Capability | Classification | Evidence / boundary |
|---|---|---|
| Deterministic client-order identity | `TRANSFERRED_TO_FLAGSHIP` | Expanded with persisted intents and ambiguity resolution. |
| Exact Demo hostname / no-mainnet guard | `TRANSFERRED_TO_FLAGSHIP` | Reimplemented in controlled M14/M15 runtime. |
| Fail-closed reconciliation concept | `TRANSFERRED_TO_FLAGSHIP` | Flagship requires exact signed quantity and zero incompatible orders. |
| Reduce-only close and two-leg flip | `TRANSFERRED_TO_FLAGSHIP` | Flagship additionally proves intermediate FLAT before fresh OPEN. |
| External supervisor/restart discipline | `TRANSFERRED_TO_FLAGSHIP` | V2 process and boot reconciliation supersede daily task design. |
| Shared data-root resolution | `TRANSFERRED_TO_FLAGSHIP` | Both use `TRADING_DATA_ROOT`; market history is not duplicated in Git. |
| Hash-chained JSONL ledger | `SUPERSEDED` | Flagship uses SQLite WAL with `synchronous=FULL` and a three-ledger economic identity. |
| L035/L028 daily cross-sectional engine | `NOT_TRANSFERRED` | Flagship champion is a distinct BTC multi-horizon momentum rule. |
| B33 independent causal replay | `NOT_TRANSFERRED` | Retained here as audit/tooling prior art; B33 remains NO_PASS. |
| G021B/G025A forced-flow machinery | `NOT_TRANSFERRED` | High-value near-miss; no exact forced-order collector in flagship authority. |
| Point-in-time universe/delisting diagnostics | `PARTIALLY_TRANSFERRED` | Method is reusable; single-BTC flagship has no cross-sectional universe problem. |
| Symbol/size-specific depth/capacity tooling | `PARTIALLY_TRANSFERRED` | Flagship models exact BTC execution but not the broad 206-name capacity surface. |
| Truncation/history invariance tests | `PARTIALLY_TRANSFERRED` | Scientific discipline persists; implementations differ. |
| Legacy canary and scheduled task | `OBSOLETE` | Unsafe ambiguity gap and no economic role after V2. |
| `B21.3.x` | `UNKNOWN_REQUIRES_AUDIT` | No matching ref or tracked occurrence in this repository. |

## High-value non-transfers

The direct forced-flow event store/labels, causal delisting/universe machinery and broad
symbol-by-size execution-cost maps deserve global indexing. They do not deserve automatic strategy
promotion: each carries explicit availability, sample or scope limits.
