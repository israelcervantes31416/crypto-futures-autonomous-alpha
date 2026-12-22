---
id: execution-and-runtime
type: operational-synthesis
status: active
updated: 2026-08-07
sources:
  - PROJECT_STATE.md
  - artifacts/forward/runtime_ledger.jsonl
  - wiki/Prospective Runtime.md
  - wiki/Execution Stack Sources.md
---

# Execution and Runtime

> **Historical page.** The research closed on 20 August 2026. No candidate, runtime or order is
> active, and the operational commands and permissions below are not current instructions. See
> [[FINAL_OVERVIEW]] for the terminal status.

## Durable invariants

- Shared backtest/runtime engine; seal violation fails before data use.
- Hash-chained ledger records reconciliation, health, intents/decisions and settlements.
- Order submission is disabled; only exact parsed Demo hostnames and allowlisted `GET` paths exist;
  mainnet is unreachable by construction.
- A sent order must have deterministic `clientOrderId` and child IDs persisted **before** send;
  ambiguous timeout is `UNKNOWN`, never retry-as-new. Reconcile REST/WebSocket, partial fills,
  cancels and restart state against venue truth.
- Stops, emergency exits and `reduceOnly` closures are lifecycle concerns; stop-limit can fail to
  execute and externally imposed targets can destroy favorable tails.
- Costs are symbol/size/condition-specific. Maker fees do not erase queue risk or adverse selection.
- Demo validates plumbing, not profitability. The agent prepares but does not send orders.

## Verified checkpoint — 2026-08-07

- Ledger: 20 entries, verified; 8 `RECONCILIATION`, 8 `HEALTH`, 4 `CASCADE_DECISION`.
- Cascades: 4 `FLAT`, 0 taken, 0 settlements, 0 PnL.
- L035: `OPERATING`, gross 0.50, 49-day warmup; L024 is the same-warmup comparator.
- Store: 259 cached objects each at 1d and 15m; seal floor 2026-07-01.
- Kill switch `false`; order submission `false`.

Read-only resumption:

```bash
python tools/claude_runtime_tick.py --status
python tools/claude_cascade_shadow_tick.py --status
```

Operational detail: [[Prospective Runtime]], [[Capacity and Execution]],
[[Execution Stack Sources]], [[Splits and Gates]].
