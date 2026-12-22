# Public release provenance

This is the original repository, with its full Git history. It was private while the research was active, from 1 to 20 August 2026, and during later maintenance. The author is Israel Cervantes Juárez (`israelcervantes31416`).

## What changed before publication

The public edition adds a route that anyone can run, and separates it from the research record:

- Added: the README, guides, two examples, their tests, a generated figure, CI, the license and the third-party notices.
- Rewritten: the rules for coding assistants and the status section, so that permissions from August 2026 cannot be read as current ones.
- Marked as historical: the notes that describe the runtime, the missions and the open tasks.
- Shortened: the five pages that described a separate private project.
- Repaired: `tools/wiki_lint.py` rejected every branch whose name was not in the status page. In an archived project it no longer does.

No strategy, result, frozen protocol, fixture or data record changed. `alpha_engine/core.py` and `alpha_engine/fixture_runner.py` are the files used in the research, byte for byte.

The tag `archive-final-20260820` marks the original scientific archive, and `archive-final-20260820-global-memory` a maintenance change made on the same day.

## What the history contains

The history was not rewritten, so commit IDs and checksums in the records still match. It also keeps details of the environment where the work was done:

- **Test account.** Some records show the virtual balance, fee tier and permission flags of an exchange Demo account. They contain no account ID, key or signature. The money was never real.
- **Local paths.** Documents and artifacts mention folders on the author's Windows computer.
- **Commit details.** Commits carry the author's name and contact addresses, and some name an assistant as co-author.
- **Other private projects.** The current files and the history differ here:
  - *Current files.* A [mission about shared market data](missions/MISSION_AUTONOMOUS_ALPHA_SHARED_DOWNLOADED_DATA_MIGRATION.md) and its [migration record](../artifacts/data_migration/autonomous_alpha_shared_downloaded_data_migration.json) name one private project. They say only that this work must not change it, and did not. Both are kept as records.
  - *History only.* Until 22 December 2026, the README, the index and three wiki pages referred to another private project and outlined its approach, data sources and runtime. The current versions no longer name or describe it.

Market datasets, credentials and the complete forward ledger are not in the history.

## What can be reproduced

| Surface | Status |
| --- | --- |
| The thirty accounting cases, the two examples, their figure and the archive linter | **Runs from a clean clone**, with no packages or data |
| About 416 of the 441 historical tests | Run offline with NumPy, SciPy, pandas, scikit-learn, pytest and `websocket-client`. Measured on 22 December 2026 with Python 3.14 on Windows; not part of CI. The rest need undistributed data, a network lookup or a Git clone. |
| Daily portfolios, funding, B33 and cascade studies | **Need historical data that is not included.** Much of it came from public exchange archives, but this repository does not guarantee that you can obtain the same files. Compare checksums before you trust a rerun. |
| G021B, the forced-liquidation study | **No longer reproducible.** Its data covered 33 markets. Only one, `BTCUSD_PERP`, was still in the author's storage on 29 August 2026. |
| Forward records from August 2026 | Kept as evidence. The published ledger stops at 20 entries. The later 20 stay private because they repeat account details. |
| `alpha_engine/multi_horizon.py`, the cascade tail-risk figure and `runtime/` | **Review before reuse.** See [known defects](REPOSITORY_MAP.md#known-defects). |

The archive record of 20 August 2026 reports 441 passing tests and 30 passing subtests. That run used the author's data. It describes that date, not a fresh clone.

## Reading the results

- A figure such as an annual return comes from a model, on data that was also used to choose the strategy. It is not the return of an account.
- `L028` and `L035` depended on a fixed list of large coins and on a long start-up period. `L042` rested on 84 trades after a search over 289 strategies.
- The Demo account proved that connections and filters worked. It says nothing about profit.

## Checks

The [quick start](PUBLIC_QUICKSTART.md#verify-a-checkout) lists the reproducible checks. CI also scans the downloaded branches and tags for secrets. `.gitleaksignore` holds two exact fingerprints for reviewed false positives: a file digest and the name of a parameter set.

On 22 December 2026, the 16 earlier pull requests pointed only to commits that were already part of `main`. The scan of the history therefore covered them too. A pattern scan reduces the risk of a leaked credential, but it cannot prove that there is none.

The Apache 2.0 license covers the project's own code and documentation. Cited works, exchange data and other third-party material keep their own rights. See the [third-party notices](../THIRD_PARTY_NOTICES.md).
