---
id: wiki-index
type: router
status: active
updated: 2026-08-07
sources:
  - PROJECT_STATE.md
---

# LLM Wiki — router

This page routes; it never overrides [[PROJECT_STATE]]. Cold start: contract → this router → 1–4
pages below. Open `PROJECT_STATE.md`, `DECISIONS.md`, missions or primary evidence only when the
question needs their authority or detail; none is mandatory initial context.

| Read | Contains | Read when |
|---|---|---|
| [[Economic State]] | Compact economic answers and missing metrics | Resuming or making a promotion decision |
| [[Alpha Memory]] | Families tested, closures, economics and reopening rules | Proposing or rejecting an alpha route |
| [[Quant Methods]] | `USED`/partial/unexploited method matrix | Selecting a model for an economic question |
| [[Data and Signals]] | Available/acquired/used/tested information | Choosing data or checking novelty |
| [[Execution and Runtime]] | Durable lifecycle invariants and latest verified checkpoint | Runtime, shadow, Demo or fills |
| [[Splits and Gates]] | Consumed/sealed windows and human boundaries | Before any acquisition or evaluation |
| [[Decisions]] | Router to durable decisions and supersessions | When a rule or rationale matters |
| [[Schema]] | Shared query/ingest/update/compaction contract | Updating the wiki |
| [[Sources]] | Reusable external/source knowledge and limits | Reusing a source |
| [[Risks]] / [[Open Questions]] | Material failure modes and unresolved questions | Designing the next test |

Deep maps only when needed: [[Lineages]], [[Mechanisms]], [[Datasets]], [[Missions]],
[[Prospective Runtime]]. History is append-only in [[log]]; dataset pointers and checksums are in
`DATA_CATALOG.json`; raw evidence remains in `artifacts/`, `data/`, code and Git.
