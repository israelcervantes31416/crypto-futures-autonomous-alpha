# Contributing

Fixes, tests and documentation are welcome. The research itself is closed, so contributions improve what is already here rather than add new strategies. I review them as time allows.

## Before you start

1. Run the [quick start](docs/PUBLIC_QUICKSTART.md). It needs only Git and Python 3.12–3.14.
2. Use the [repository map](docs/REPOSITORY_MAP.md) to find the code or document you want to change.
3. Open an [issue](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/issues) with a short description of your approach. For a typo or a broken link, go straight to a pull request.

## What helps most

- A small synthetic case that shows a bug or an untested boundary.
- A portability problem on Windows or Linux, with the exact command and error.
- A clearer explanation, or a better link between a result and its evidence.

For a bug, include your revision, operating system, Python version, and what you expected to happen.

## Add a synthetic case

New cases go in [`tests/test_public_examples.py`](tests/test_public_examples.py). Choose inputs small enough to check on paper, work out the expected values without calling `alpha_engine`, and compare them with what the engine returns.

The thirty files in `fixtures/economic/` are a frozen set. Do not edit them or add to them.

## What needs a discussion first

Some files are identified by checksum in a frozen protocol, so any change to them, even a harmless one, breaks that link. They include `alpha_engine/core.py`, `alpha_engine/fixture_runner.py`, `tests/test_economic_fixtures.py` and the files in `artifacts/freezes/`. If you find a defect there, open an issue with a small reproduction instead of a patch.

To check whether a file is listed, search for its digest:

```console
git show HEAD:alpha_engine/core.py | sha256sum
git grep -l <digest>
```

On Windows, run the first command in Git Bash, because PowerShell can change the bytes.

Please also leave these as they are:

- Historical verdicts, evidence files and dated records. If one looks wrong, open an issue and point to the source.
- Folder names. Tests and checksums depend on them.
- The retired collectors, runtime and exchange connections. Do not start them, and do not open sealed data.

Do not submit credentials, account records, market datasets or material that you cannot redistribute.

`AGENTS.md` and `CLAUDE.md` contain rules for coding assistants. They mention the maintainer's private workspace, which you do not need.

## Submit a pull request

1. Branch from `main` and keep the change to one topic.
2. For a code fix, add a test that fails before the change and passes after it. Use only the standard library and synthetic inputs in the public checks.
3. Run the commands in [Verify a checkout](docs/PUBLIC_QUICKSTART.md#verify-a-checkout) and list the results in the pull request.

CI repeats those checks on Ubuntu and Windows. You do not need to run the full historical suite: part of it depends on data that is not distributed.

By submitting original code, you offer it under the [Apache 2.0 license](LICENSE). Name any third-party material and its license.
