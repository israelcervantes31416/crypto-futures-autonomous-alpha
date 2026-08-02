# M05 checkpoint — persistent incremental LLM Wiki

## Decision

Implement a small semantic layer instead of moving or rewriting raw research.
The canonical route is now `AGENTS/CLAUDE → PROJECT_STATE → index → focal wiki
page → authoritative source/artifact → necessary code`.

The MISSION-05 activation prompt said the frozen SELECTION was closed. That phrase
was initially attributed to the user as an effective administrative closure. The
user later corrected the provenance: ChatGPT generated the erroneous prompt and
the user neither ran nor closed the evaluation. The corrected durable state is
`SEALED_UNACQUIRED_AWAITING_AUTHORIZATION`. See [[Selection 2025]] and the
[[artifacts/results/m05_selection_2025_provenance_correction|provenance correction]].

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
- README, AGENTS, CLAUDE and PROJECT_STATE were repaired for MISSION-05. The
  administrative SELECTION closure recorded in this original checkpoint was
  subsequently audited and superseded without deleting its history.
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
[[Selection 2025]] is a valid clean gate, not a missing-result gap. It remains
sealed and requires explicit human authorization for one frozen evaluation. This
does not block clean DEVELOPMENT: the next economic work can pursue a reversible
lineage or independent mechanism reproduction while leaving the holdout untouched.
