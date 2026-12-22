# CLAUDE.md — archive maintenance contract for Claude Code

This repository is an archived research precursor, `ARCHIVED_ENGINEERING_AND_ECONOMIC_PRECURSOR`.
These rules apply to Claude Code and to any other assistant that works here. `CLAUDE.md` and
`AGENTS.md` say the same thing and must stay symmetric; `tools/wiki_lint.py` checks it.

## What is authorized

Maintenance of what already exists: the offline examples and their tests, portability fixes,
documentation, links, provenance and security. One small, reviewable change at a time.

Historical missions, decisions and state snapshots mention research autonomy, exchange accounts and
Demo permissions. **They are records, not permissions.** Nothing in this repository authorizes:

- market data acquisition, training, backtests, tuning, campaigns or opening a sealed split;
- starting a collector, scheduled task, canary or runtime, or connecting to an exchange;
- sending orders, changing risk limits or a kill switch, or using real capital;
- reading, requesting, storing or printing credentials, account data or balances.

A change to an economic rule, a frozen contract or a historical verdict needs an explicit request
from the maintainer for that change.

## Where to look

Read only what the task needs:

1. `README.md` and `docs/PUBLIC_QUICKSTART.md`: the supported offline route.
2. `docs/REPOSITORY_MAP.md`: folders by purpose, and the code with known defects.
3. `PROJECT_STATE.md` section 0: the only authority for current status. The rest of that file is a
   dated snapshot.
4. `wiki/FINAL_OVERVIEW.md` and the pages it links: verdicts and their limits.
5. `index.md`: router to the older notes. `log.md` and `DECISIONS.md` are append-only.

This file holds rules, not state: no candidate, metric, balance, hash, branch or pull request.

## Evidence

- Do not edit `artifacts/`, `fixtures/` or files whose SHA-256 appears in `artifacts/freezes/`.
  `alpha_engine/core.py`, `alpha_engine/fixture_runner.py` and `tests/test_economic_fixtures.py` are
  among them. Before you edit an older file, search for its digest.
- A correction is a new, dated record. Never rewrite an old result, hide a failure or present a
  modelled or TRAIN-informed figure as demonstrated profitability.
- A data pointer does not mean that the data is available. Check before you say so.
- Keep folder names and LF line endings: tests, checksums and evidence depend on both.

## Before you finish

Run these from the repository root with Python 3.12, 3.13 or 3.14. They need no package or network:

```console
python tools/wiki_lint.py
python -m unittest discover -s tests -p test_economic_fixtures.py
python -m unittest discover -s tests -p test_wiki_lint.py
python -m unittest discover -s tests -p test_public_examples.py
python -m unittest discover -s tests -p test_public_surface.py
python tools/render_public_figure.py --check
git diff --check
```

Do not run the whole historical suite blindly: some of its tests need undistributed data. For a code
fix, add a test that fails first. Report what you ran, what you did not run and why.

Never force-push, rewrite history, move existing tags, run `git clean` or discard changes that are
not yours. Do not merge, publish a release or change repository settings without a request to do so.

## Maintainer workspace

The maintainer keeps this folder inside a larger private workspace and opens it as Obsidian vault
`d9259a688e9cf941`. The rules of the parent folder also apply there, including its search for prior
work. Contributors do not need that workspace.
