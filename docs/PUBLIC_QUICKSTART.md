# Offline quick start

The examples and checks need Git and CPython 3.12, 3.13 or 3.14. They use only the standard library. After cloning, they need no network, account or market data.

- [Windows (PowerShell)](#windows-powershell)
- [Linux](#linux)
- [Try the examples](#try-the-examples)
- [Verify a checkout](#verify-a-checkout)
- [Troubleshooting](#troubleshooting)

## Windows (PowerShell)

```powershell
git clone https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha.git
cd crypto-futures-autonomous-alpha
py -3.14 --version
py -3.14 -m alpha_engine.fixture_runner
py -3.14 -m examples.portfolio_accounting
py -3.14 -m examples.intrabar_ambiguity
```

Replace `3.14` with `3.13` or `3.12` if that is the version you have. If `py` is not installed, check `python --version` and use `python` instead of `py -3.14`.

## Linux

```bash
git clone https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha.git
cd crypto-futures-autonomous-alpha
python3 --version
python3 -m alpha_engine.fixture_runner
python3 -m examples.portfolio_accounting
python3 -m examples.intrabar_ambiguity
```

If `python3` is older than 3.12, use a versioned name such as `python3.12`.

There is nothing to install, so a virtual environment is optional. If you want one, create it as `.venv`, which Git ignores here.

## Try the examples

The commands below say `python`. Use the interpreter you chose above. All inputs are invented.

### Fixture runner

`python -m alpha_engine.fixture_runner` checks thirty small accounting cases and prints a JSON report. It starts with:

```text
{
  "failed": 0,
  "fixture_count": 30,
  "passed": 30,
```

The rest lists the final equity, cash and ledger size of each case. If a case does not match its expected values, the program stops with an `AssertionError` instead of printing the report. Each file in [`fixtures/economic/`](../fixtures/economic/) contains the inputs, the expected result and the manual calculation.

### Portfolio accounting

`python -m examples.portfolio_accounting` prints:

```text
Ledger (USDT)
event    asset  quantity     price  realized     fee  funding
FILL     ALPHA    +40.00   50.0500   +0.0000  1.0010  +0.0000
FILL     BETA      -8.00  249.7500   +0.0000  0.9990  +0.0000
FUNDING  ALPHA     +0.00   51.0000   +0.0000  0.0000  -0.4080
FUNDING  BETA      +0.00  248.0000   +0.0000  0.0000  +0.3968
FILL     ALPHA    -15.00   51.9480  +28.4700  0.3896  +0.0000

Equity (USDT)
initial collateral    10000.0000
realized PnL            +28.4700
funding                  -0.0112
fees                     -2.3896
cash                  10026.0692
unrealized PnL          +31.7500
equity                10057.8192

Spread and slippage: 4.7800, already inside the fill prices
Ledger reconciliation: PASS
```

The account starts with 10,000 USDT, buys 40 units of ALPHA at a reference price of 50 and sells 8 units of BETA short at 250. Each fill is 10 basis points worse than the reference price: 4 for half of the spread and 6 for slippage. The fee is 5 basis points of the filled value.

Three details are easy to get wrong:

- **Signs.** A positive quantity is a purchase. With a positive funding rate, a long position pays and a short position receives.
- **Costs counted twice.** Spread and slippage already make the fill prices worse. The last lines show their total for information only. Subtracting it from the equity again would be an error.
- **Open positions.** Cash changes only with realized profit, fees and funding. The remaining 25 ALPHA and 8 BETA are valued at the closing marks, 53 and 255.

`PASS` means that the ledger entries add up to the cash balance and to the size of each position.

### Intrabar ambiguity

`python -m examples.intrabar_ambiguity` prints:

```text
Entry 100. LONG: stop 95, target 110. SHORT: stop 105, target 90.

side   open  high  low  result        exit  PnL/unit
LONG    100   104   97  still open       -         -
LONG    100   112   98  TAKE_PROFIT    110       +10
LONG    100   112   94  STOP            95        -5  ambiguous
LONG     92    96   90  STOP            92        -8
LONG    113   115  111  TAKE_PROFIT    113       +13
SHORT   100   103   96  still open       -         -
SHORT   100   102   88  TAKE_PROFIT     90       +10
SHORT   100   106   88  STOP           105        -5  ambiguous
SHORT   108   110  104  STOP           108        -8
SHORT    87    89   85  TAKE_PROFIT     87       +13

LONG: the ambiguous bar counts as -5. If the target came first, it would be +10.
SHORT: the ambiguous bar counts as -5. If the target came first, it would be +10.
```

A bar shows how high and how low the price went, but not in which order. When both the stop and the target lie inside the bar, the engine assumes the stop. That avoids counting a profit that may never have existed.

If the bar opens beyond a level, the exit uses the opening price. A gap through the stop therefore loses more than planned, and a gap beyond the target gains more. The rule is stricter than reality in one case: when a bar opens beyond the target and later reaches the stop, the engine still assumes the stop.

## Verify a checkout

Run these from the repository root. CI runs the same checks on Ubuntu and Windows with each supported Python version.

```console
python tools/wiki_lint.py
python -m unittest discover -s tests -p test_economic_fixtures.py
python -m unittest discover -s tests -p test_wiki_lint.py
python -m unittest discover -s tests -p test_research_os_contract.py
python -m unittest discover -s tests -p test_public_examples.py
python -m unittest discover -s tests -p test_public_surface.py
python tools/render_public_figure.py --check
git diff --check
```

The first command reports `"passed": true`. Each `unittest` command ends with `OK`. The figure check prints `figure is current`, and the last command prints nothing.

If you change an example, run `python tools/render_public_figure.py` to update its figure, and update the output quoted on this page.

These checks do not cover the full historical suite. [What can be reproduced](PUBLIC_RELEASE_PROVENANCE.md#what-can-be-reproduced) explains why.

## Troubleshooting

**`python` or `py` is not found.** On Linux, try `python3`. On Windows, try the other of the two names. If neither works, install a supported version from [python.org](https://www.python.org/downloads/).

**`No module named 'alpha_engine'` or `No module named 'examples'`.** Run the command from the repository root, and use `python -m examples.portfolio_accounting` rather than the path to the file.

**`No such file or directory: 'fixtures/economic/manifest.json'`.** The fixture runner looks for its files from the current folder. Go to the repository root.

**`python -m unittest tests.test_public_examples` fails.** `tests/` is not an importable package. Use the `discover` commands above.

**`No module named 'numpy'`.** You started a historical test or tool. The quick start and its checks do not need it.

**The contract test fails in a ZIP download.** It asks Git whether local settings are ignored, so it needs a clone. The examples work in both.

**Git shows whole files as changed.** Text files here use LF line endings. Set your editor to keep the existing line endings.

## Historical environments

`requirements-research.txt` records one dependency of a single past study. It is not an installation list, and you do not need it. Do not start the collectors, the runtime or the campaign tools: [SECURITY.md](../SECURITY.md#do-not-run-the-retired-runtime) says which they are.
