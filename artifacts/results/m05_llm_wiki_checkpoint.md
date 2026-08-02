# M05 checkpoint — persistent incremental LLM Wiki

## Decision

Implement a small semantic layer instead of moving or rewriting raw research.
The canonical route is now `AGENTS/CLAUDE → PROJECT_STATE → index → focal wiki
page → authoritative source/artifact → necessary code`.

The user declared the frozen SELECTION closed. No result, consumed-data manifest
or later remote commit exists in the audited scope, so the durable state is
`CLOSED_BY_USER_RESULT_UNINGESTED`: do not reopen, do not promote and do not
invent PASS/NO_PASS. See [[Selection 2025]].

## Components

- [[index]] and append-only [[log]].
- Hubs: [[Missions]], [[Lineages]], [[Mechanisms]], [[Risks]], [[Datasets]],
  [[Sources]], [[Decisions]] and [[Open Questions]].
- Six lineage pages plus [[Funding Carry]], [[Liquidation Risk]],
  [[Capacity and Execution]], [[Binance Public Data]] and [[Splits and Gates]].
- [[Schema]] defines raw/wiki/schema layers, provenance and incremental ingest.
- `tools/wiki_lint.py` detects broken/ambiguous wikilinks, orphan wiki pages,
  required frontmatter/provenance, large pages, stale state and tracked
  `.obsidian` configuration.

## Audit and repair

- Initial audit: 35 Markdown files; only one contained wikilinks.
- Raw missions/specs/results remain in place and are not duplicated into notes.
- `DECISIONS.md` is the single decisions authority; a duplicate hub was rejected.
- README, AGENTS, CLAUDE and PROJECT_STATE were repaired for MISSION-05 and the
  administrative SELECTION closure.
- `.obsidian/` remains local, ignored and untracked; graph/backlinks plugins were
  already enabled.

## Validation

- Wiki lint: no broken links, duplicate basenames, orphan wiki pages, missing
  provenance, stale router state or tracked `.obsidian` files.
- Full suite: 68 tests PASS.
- `compileall`, `git diff --check` and historical Lineage-007 freeze rebuild PASS.
- `independent_cross_agent_reproduction = PENDING`.

## Opinion and next priority

The wiki now materially reduces context reloading without becoming a new product.
The main unresolved knowledge gap is the missing artifact for [[Selection 2025]].
That gap blocks promotion, not DEVELOPMENT: the next economic work can pursue a
clean reversible lineage or independent mechanism reproduction while treating the
unknown selection outcome as unavailable information.
