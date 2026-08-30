---
id: precursor-engineering-lineage
type: capability-genealogy
status: archived-canonical
updated: 2026-08-29
sources:
  - runtime
  - tests/test_claude_runtime.py
  - artifacts/results/m11_opportunity_matrix.json
  - artifacts/results/m11_invariance_audit.json
---

# Engineering Lineage

## What the precursor built

The stack progressed from causal backtest accounting to a shared backtest/shadow engine, sealed
post-period data acquisition, a hash-chained append-only ledger, deterministic client-order IDs,
venue filter quantization, partial-fill reporting, `reduceOnly` exit construction, three-view
reconciliation, restart reconstruction, a kill switch, exact Demo hostname allowlists and a
scheduled daily shadow tick. It also empirically tested truncation/history invariance and moved
reusable downloaded market data behind `TRADING_DATA_ROOT`.

## Corrected safety verdict

The order path was **not production-safe**. M11 explicitly found that the legacy ledger committed a
book intent, not each child in `PENDING_CREATE`, and that the venue layer did not distinguish a
definite reject from an ambiguous write. Deterministic IDs made a good recovery design possible,
but query-by-ID recovery was not implemented. There was no authoritative live PositionBook; state
was derived from reconciliation. The JSONL ledger was hash-chained but did not provide SQLite/WAL
transactional durability.

Therefore the historical “canary ready” language is superseded. No orders were sent, so no unsafe
write occurred. The flagship V2 later implemented durable intent state, ambiguity resolution,
exact venue proof, intermediate FLAT proof on flips, and external supervision.

## Operational retirement

The last local ledger audit on 2026-08-20 found 40 valid entries: 14 RECONCILIATION, 14 HEALTH and
12 CASCADE_DECISION, all shadow-only. The scheduled task is disabled and preserved for provenance.
The 20 newer entries remain local because publishing exact Demo account metadata would violate the
current security contract.

## Additional forensic defects confirmed 2026-08-29 (AF-0015 canonical re-audit)

Two further confirmed, scoped defects, independent of the order-path findings above:

- **Execution-bar leakage in `alpha_engine/multi_horizon.py`.** Line 519 sizes entry-bar notional
  from `execution_quote_volume[entry_day, column]` — the entry bar's *completed* volume — rather
  than the causal helper already present at line 299 (`history[... : decision+1, column]`). This is
  a future-completed-bar leakage defect in that sizing path specifically; it does not retroactively
  reopen any closed lineage that did not use this exact sizing call.
- **L042's Expected Shortfall metric is diluted by inactive days.** `tools/claude_l041_cascade_engine.py:477`
  averages the tail quantile over the full ~1,827-day series (52 active trading days), producing a
  reported ES near `-$12`/day against a mean losing day near `-$1,057`. This is a metric-construction
  defect, not evidence that the tail is small; it does not change L042's `REJECTED FOR PROMOTION`
  verdict (search multiplicity and edge decay remain the binding reasons — see [[Cascade Exhaustion]]
  and [[Alpha Memory]]), but any future reuse of that ES helper must fix the day-count denominator
  first.

## Durable engineering lessons

- Persist the child intent before the network write.
- An ambiguous write is resolved by deterministic identity lookup, never replayed blindly.
- Position sign is not exact position proof.
- A hash chain detects history edits but does not alone guarantee crash durability.
- Demo validates plumbing, not economics.
- Exact hostname parsing is a security property; substring and prefix checks are unsafe.
- `FLAT` and “no action” must be recorded when they are strategic decisions.
