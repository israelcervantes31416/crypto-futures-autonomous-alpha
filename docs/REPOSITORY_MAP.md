# Repository map

Every top-level folder, grouped by purpose. Names such as `claude_l041_cascade_engine.py` or `greenfield/` come from the original work. They stay as they are because tests, checksums and evidence refer to those paths.

Most historical documents are in Spanish. The pages linked from the README are in English unless marked otherwise.

## Start here

| Path | What it is for |
| --- | --- |
| `examples/` | Two synthetic programs that run offline |
| `fixtures/economic/` | Thirty hand-calculated accounting cases |
| `docs/` | Public guides, plus the original missions and specifications |
| `.github/` | CI workflow and a prepared, unapplied branch-protection file |

## Checked on every change

| Path | What it does | Tests |
| --- | --- | --- |
| `alpha_engine/core.py` | Fills, costs, funding, positions, ledger reconciliation and intrabar exits | `test_economic_fixtures.py`, `test_public_examples.py` |
| `alpha_engine/fixture_runner.py` | Runs the thirty cases against the core | `test_economic_fixtures.py` |
| `examples/` | The two examples in the quick start | `test_public_examples.py` |
| `tools/render_public_figure.py` | Draws the README figure from the examples | `test_public_surface.py` |
| `tools/wiki_lint.py` | Checks the links and status notes of this archive | `test_wiki_lint.py` |

## Preserved research

This code records how each study worked. It is not maintained as a product, and most of it needs NumPy and data that is not distributed. No public step runs it.

| Purpose | Where |
| --- | --- |
| Daily portfolios, funding and carry | `alpha_engine/lineage_*.py`, `alpha_engine/multi_horizon.py`, `alpha_engine/portfolio.py` |
| B33 replay: open interest and funding | `alpha_engine/b33.py`, `alpha_engine/data.py` |
| Price cascades | `tools/claude_l041_*.py` to `tools/claude_l046*.py` |
| Later studies, including forced liquidations | `greenfield/`, `tools/run_g*.py`, `tools/claude_g*.py` |
| Passive orders | `greenfield/passive_fill.py`, a simulator built on explicit assumptions. It does not reconstruct a real order queue. |
| Universe, capacity and statistical diagnostics | The other `tools/claude_*.py` files |
| Market data acquisition | `alpha_engine/*_data.py`, `tools/acquire_*.py`, `tools/*_acquire.py` |
| Retired runtime | `runtime/`, `tools/claude_runtime_tick.py`, `tools/claude_cascade_shadow_tick.py`, `tools/claude_canary_execute.py`, `tools/run_g025a_force_order_collector.py` |

The last two groups use the network, and so do a few of the study tools. [SECURITY.md](../SECURITY.md#do-not-run-the-retired-runtime) explains which files you should not start.

## Evidence and notes

| Path | What it holds |
| --- | --- |
| `artifacts/freezes/` | Rules fixed by checksum before a study ran |
| `artifacts/results/` | Results, including failed and void runs |
| `artifacts/forward/` | Decisions recorded without orders in August 2026 |
| `artifacts/preflight/`, `artifacts/authorizations/`, `artifacts/data_migration/` | Readiness checks, permissions of that time and a data-move inventory |
| `EXPERIMENT_PROTOCOL.md` | The economic rules fixed at the start, including those of the B33 study (in Spanish) |
| `ARCHIVE_MANIFEST.md`, `archive_manifest.json` | What the archive contained when the research closed |
| `DATA_CATALOG.json` | Where each dataset was, with its dates and checksums. The data itself is not here. |
| `experiment_registry/` | Early list of experiments |
| `docs/missions/`, `docs/research/` | Original work orders and specifications (mostly in Spanish) |
| `docs/archive/` | Superseded documents, kept for history |
| `wiki/`, [`index.md`](../index.md) | Research notes, linked for Obsidian |
| `PROJECT_STATE.md`, `DECISIONS.md`, `log.md` | Status, decisions and chronological log (in Spanish) |
| `AGENTS.md`, `CLAUDE.md` | Maintenance rules for coding assistants |

A mission marked `ACTIVE`, or a page that mentions a current candidate, describes the day it was written. Section 0 of `PROJECT_STATE.md` has the present status.

## Known defects

These defects are preserved on purpose, because results were produced with them. Review the code before you reuse it.

| Where | Defect | Effect |
| --- | --- | --- |
| `alpha_engine/multi_horizon.py`, entry sizing | Sizes the entry with the traded volume of the day in which it enters, which is not known until that day ends | Looks ahead in that sizing step. Results that rely on it are not causal. |
| `tools/claude_l041_cascade_engine.py`, expected shortfall | Averages the worst days over the whole calendar, including days without trades | Makes tail risk look far too small for the cascade studies |
| `alpha_engine/b33.py` | The `exit_on_state_flip` setting in the protocol never reaches the code | Policies B33-09 and B33-10 are one executed policy, not two |
| `runtime/` | Does not save each child order before sending it, cannot resolve an order with an unknown outcome, and has no authoritative position record | Not safe for production |
| `alpha_engine/core.py` | Does not reject every invalid input. For example, a mark of `NaN` in a funding event makes the equity `NaN`, and `reconcile()` still passes. | Check that prices are finite and that each bar is consistent before you call it |

The first three were confirmed in a review of 29 August 2026 and the fourth in an earlier audit. [Engineering lineage](../wiki/ENGINEERING_LINEAGE.md) and [economic lineage](../wiki/ECONOMIC_LINEAGE.md) have the details. The last one was found while preparing the public edition. The file is identified by checksum in the B33 protocol, so it is documented here instead of changed.

## Terms used in the records

| Term | Meaning |
| --- | --- |
| `TRAIN`, `DEVELOPMENT` | Data used to build and choose strategies. A result on it is not proof. |
| `VALIDATION`, `SELECTION`, `CONFIRMATION`, `TEST` | Data kept apart for later checks. Some of it was used once, and some was never opened. |
| `NO_PASS` | The study did not meet criteria fixed in advance |
| Freeze, contract | A rule or file fixed by checksum before a study runs |
| Lineage, `L035` | One numbered line of strategy research |
| `G021B` | One study of the last phase, about forced liquidations |
| Shadow | Decisions recorded against live public data, with no orders |
| Demo | An exchange test account with virtual money |
| Expected shortfall, `ES` | The average loss on the worst days |
