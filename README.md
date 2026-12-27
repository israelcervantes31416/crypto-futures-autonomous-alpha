![Crypto Futures Autonomous Alpha](docs/assets/autonomous-alpha.svg)

# Crypto Futures Autonomous Alpha

[![Apache 2.0 license](https://img.shields.io/badge/license-Apache_2.0-6B5BB5)](LICENSE)
[![Release v0.1.0-offline-archive](https://img.shields.io/badge/release-v0.1.0--offline--archive-6B5BB5)](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/releases/tag/v0.1.0-offline-archive)
[![Python 3.12–3.14](https://img.shields.io/badge/Python-3.12_to_3.14-1C537D)](docs/PUBLIC_QUICKSTART.md)
[![Offline checks](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/actions/workflows/offline-checks.yml/badge.svg?branch=main)](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/actions/workflows/offline-checks.yml)

**An open archive of research on crypto-futures portfolios, event-driven strategies and execution costs, with small offline examples that you can run and check.**

I set out to build a system that would find and trade its own edge in crypto futures. Over a few weeks in August 2026 I tested daily portfolios of many coins, funding and carry, price cascades and forced liquidations. Then I looked at what was left after costs, luck and the number of things I had tried.

**None of it justified trading.** No strategy here showed a profit on clean, unseen data. You can still use a small accounting engine, hand-calculated test cases, and a detailed record of what failed and why. This is not a trading bot to deploy.

## Try it

You need Git and Python 3.12, 3.13 or 3.14. There is nothing to install, and no account or market data is involved.

```console
git clone https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha.git
cd crypto-futures-autonomous-alpha
python -m alpha_engine.fixture_runner
python -m examples.portfolio_accounting
python -m examples.intrabar_ambiguity
```

Use `py` on Windows or `python3` on Linux if `python` is not found. The [quick start](docs/PUBLIC_QUICKSTART.md) has the steps for each system, the expected output and fixes for common errors.

| Command | What it shows |
| --- | --- |
| [Fixture runner](alpha_engine/fixture_runner.py) | Runs 30 synthetic accounting cases, each with its calculation written out by hand. |
| [Portfolio accounting](examples/portfolio_accounting.py) | Follows two futures positions through fills, fees, funding and marking, and explains the final equity. |
| [Intrabar ambiguity](examples/intrabar_ambiguity.py) | Shows why a price bar cannot tell you whether the stop or the target came first, and what the engine assumes. |

![Two charts generated from the examples. The first splits a change in equity into realized and unrealized profit, funding and fees. The second shows a bar that reaches both a target and a stop.](docs/assets/offline-examples.svg)

All the numbers are invented.

## What you can reuse

| Part | Use it for |
| --- | --- |
| [`alpha_engine/core.py`](alpha_engine/core.py) | Fills with spread, slippage, impact and fees; positions, funding, and a ledger that must explain the cash balance |
| [`fixtures/economic/`](fixtures/economic/) | Thirty small cases in JSON for checking your own accounting engine |
| [`tools/wiki_lint.py`](tools/wiki_lint.py) | A model for checking a linked Markdown archive for broken links, orphan pages and contradictory status notes. Its page list is specific to this project. |

These use only the standard library, and their tests run on Ubuntu and Windows for every change. The rest of the code is kept as a record of the research. Some of it has [known defects](docs/REPOSITORY_MAP.md#known-defects), so read that list before you reuse anything.

## What the research found

| Line of work | Outcome |
| --- | --- |
| Daily portfolios of many coins | The candidates that came closest to use. They were chosen with training data, depended on a fixed list of large coins and were never confirmed on clean data. |
| Funding and carry | Did not pass. The B33 study had positive results after pessimistic costs, but they were too concentrated in a few months and too hard to exit. |
| Price cascades | Not promoted. There were 84 trades to support a search over 289 strategies, and the effect faded in later years. |
| Forced liquidations | A near miss. It improved a modelled portfolio, but failed the stability and tail-risk checks. The broad dataset behind it no longer exists. |
| Order runtime | Not safe for production. It could not recover from an order whose outcome was unknown. It never sent one. |

The [final overview](wiki/FINAL_OVERVIEW.md) gives the figures with their limits. The [economic](wiki/ECONOMIC_LINEAGE.md) and [engineering](wiki/ENGINEERING_LINEAGE.md) histories explain each line of work, and [negative knowledge](wiki/NEGATIVE_KNOWLEDGE.md) collects the lessons.

What this archive does not give you:

- **Data.** Market data is not included. A path in the data catalog says where a file once was, not that you can get it. [What can be reproduced](docs/PUBLIC_RELEASE_PROVENANCE.md#what-can-be-reproduced) separates the cases.
- **Tests.** The public checks cover the examples and the parts listed above, not the whole historical suite.
- **Runtime.** Code that once read from an exchange is retired. Nothing in the quick start uses it, and you should not start it.

## Find your way

- The [repository map](docs/REPOSITORY_MAP.md) groups the folders by purpose and lists the known defects.
- The [archive index](index.md) leads into the research notes. Many are in Spanish.
- [Release provenance](docs/PUBLIC_RELEASE_PROVENANCE.md) explains what the public history contains.

This archive follows my first project, [Crypto Futures Quant Lab](https://github.com/israelcervantes31416/crypto-futures-quant-lab).

## Contribute

I welcome small synthetic cases that break an accounting assumption or the engine's intrabar rule, portability fixes, and clearer documentation of the evidence behind a result. The research is closed and its fixtures are frozen, so new cases go in the [public tests](tests/test_public_examples.py). Start with [CONTRIBUTING.md](CONTRIBUTING.md). For a security or privacy concern, follow [SECURITY.md](SECURITY.md).

The project's own code is under the [Apache License 2.0](LICENSE). The [third-party notices](THIRD_PARTY_NOTICES.md) list the exceptions.
