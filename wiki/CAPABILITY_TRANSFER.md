---
id: precursor-capability-transfer
type: transfer-audit
status: archived-canonical
updated: 2026-12-22
sources:
  - runtime
  - alpha_engine
  - tools
---

# Capability Transfer Audit

Which ideas from this archive were carried into later work. The later project is private, so this
page classifies only what exists here. The classifications date from 2026-08-20; the descriptions
of the other project were removed on 2026-12-22.

| Capability in this archive | Classification | Boundary |
|---|---|---|
| Deterministic client-order identity | `TRANSFERRED` | Only the idea. Here it lacks persisted child intents and ambiguity recovery. |
| Exact Demo hostname / no-mainnet guard | `TRANSFERRED` | Parsed-hostname comparison, never substring matching. |
| Fail-closed reconciliation concept | `TRANSFERRED` | Here it compares modelled, ledger and venue views. |
| Reduce-only close | `TRANSFERRED` | Built and tested offline here; no order was ever sent. |
| Restart discipline | `TRANSFERRED` | Here it was a daily scheduled task, now retired. |
| Shared data-root resolution | `TRANSFERRED` | `TRADING_DATA_ROOT`; market history is not stored in Git. |
| Hash-chained JSONL ledger | `SUPERSEDED` | Detects edits but gives no transactional durability. |
| L035/L028 daily cross-sectional engine | `NOT_TRANSFERRED` | Preserved here as research evidence. |
| B33 independent causal replay | `NOT_TRANSFERRED` | Retained here as audit/tooling prior art; B33 remains NO_PASS. |
| G021B/G025A forced-flow machinery | `NOT_TRANSFERRED` | High-value near-miss, preserved here. |
| Point-in-time universe/delisting diagnostics | `PARTIALLY_TRANSFERRED` | The method is reusable. |
| Symbol/size-specific depth/capacity tooling | `PARTIALLY_TRANSFERRED` | Valid only for the measured symbols, sizes and conditions. |
| Truncation/history invariance tests | `PARTIALLY_TRANSFERRED` | The discipline persists; implementations differ. |
| Legacy canary and scheduled task | `OBSOLETE` | Unsafe ambiguity gap. Do not run them. |
| `B21.3.x` | `UNKNOWN_REQUIRES_AUDIT` | No matching ref or tracked occurrence in this repository. |

## High-value non-transfers

The direct forced-flow event store/labels, causal delisting/universe machinery and broad
symbol-by-size execution-cost maps deserve indexing as prior art. They do not deserve automatic
strategy promotion: each carries explicit availability, sample or scope limits.
