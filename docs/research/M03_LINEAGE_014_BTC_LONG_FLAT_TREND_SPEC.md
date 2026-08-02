# M03 Lineage-014 — BTC long/flat trend risk premium

Date frozen before replay: 2026-08-01

Status: `CLOSED_DEVELOPMENT_FAIL`

Canonical DEVELOPMENT contract SHA-256:
`316f9561e59ed86c30c2ed8662bdfa66b145489179fbdeb4c98991e6e96d7138`

## Hypothesis and role

BTC has a positive long-run risk premium but deep drawdowns make unconditional
futures exposure economically fragile. A slow 50/200-day regime filter may retain
large persistent advances while staying flat through prolonged bear regimes. The
candidate is BTCUSDT perpetual long/flat, not short, cross-sectional, carry-led,
or leveraged. Its edge claim is conditional risk exposure and drawdown control,
not market neutrality.

This is distinct from Lineage-008's ten-asset long/short 20/60/120-day ensemble.
It uses one most-liquid contract, no altcoin survival dependency, one canonical
trend rule and a direct always-long benchmark.

## Frozen data and boundary

- Input: exact B24 TRAIN daily cache SHA-256
  `f4df986f0cbe971fe957f884f96631af7330c5b266361fb995d1f6357e127e22`.
- Symbol: `BTCUSDT` only. Calendar 2020 is warmup. Economic score starts
  `2021-01-04` and ends with a forced flatten at the `2024-12-31` execution open.
- B24/B10 validations are consumed and prohibited. B33, TEST and CONFIRMATION are
  not loaded.
- Public Binance BTCUSDT 2026 history is the predeclared temporal SELECTION
  holdout. It remains `SEALED_UNACQUIRED` until a DEVELOPMENT pass and explicit
  human authorization.

## Candidate

At each UTC Monday execution open, using closes through the preceding UTC day:

- LONG iff the prior close is above its trailing 200-day simple moving average
  and the trailing 50-day average is above the 200-day average;
- otherwise FLAT;
- enter $50,000 notional on fixed $100,000 reference capital at the causal
  `execution_open`; quantity remains fixed until exit;
- do not rebalance or compound while the signal remains unchanged;
- exit on the next Monday open after the signal becomes false;
- force flat at the final 2024-12-31 execution open.

No stop, volatility target, parameter grid, short position, leverage or alternate
moving average may replace this candidate.

## Economics and risk

- Funding before an entry fill is excluded; funding after entry is paid by the
  long. Exit-day funding before 00:30 belongs to the old position.
- Baseline all-in cost is 10 bps per dollar of position delta; adverse is 20 bps.
- Capacity uses only prior 28 completed days' median quote volume. Each delta
  must be at most 0.25%; scalable capital is reported.
- Conservative maintenance is 5% of marked notional. Daily low marks the long
  for minimum equity/maintenance buffer; missing live data fails closed.
- No compounding: realized PnL remains cash and every new entry is $50,000.

## Immutable DEVELOPMENT floors

All must pass:

- baseline and adverse PnL positive;
- fixed-capital annualized return at least 6% baseline and 4% adverse;
- baseline daily Sharpe at least 0.80 and profit factor at least 1.15;
- maximum drawdown at most 12%;
- both chronological halves, at least 3/4 years and at least 9/16 quarters
  positive;
- leave-best year remains positive and at least three completed long episodes;
- zero-funding PnL remains positive;
- exact short/flat signal inversion loses before costs;
- an extra seven-day signal delay remains positive in both halves under adverse
  costs;
- versus an always-long $50,000-notional benchmark, candidate Sharpe is at least
  0.30 higher and candidate drawdown no more than 60% of benchmark drawdown;
- no capacity breach, scalable capital at least $5 million, minimum adverse
  maintenance buffer at least 10x and ledger reconciliation below $0.01.

Failure closes the exact candidate without opening 2026. Passing freezes the
engine, rule, costs, benchmark, floors and a 2026 allowlist, then stops for human
SELECTION authorization. It does not authorize Demo, orders, TEST, CONFIRMATION
or capital.

The frozen evaluation failed and the candidate is closed without opening 2026.
See `artifacts/results/m03_lineage_014_btc_long_flat_checkpoint.md`.

`independent_cross_agent_reproduction = PENDING`.
