# M03 Lineage-012 — slow cross-sectional futures reversal

Date frozen before replay: 2026-08-01

Status: `CLOSED_DEVELOPMENT_FAIL_DATA_INVALID`

Canonical DEVELOPMENT contract SHA-256:
`b3290e7e7d4271f0ee528e4be0ca6717b55e55cd9136421df9be482e64b432c6`

## Hypothesis and distinction

Crypto assets that underperform their peers over roughly two months may recover
over the next two months as crowded positioning, liquidity provision and
overreaction unwind. Lineage-012 is a USD-M perpetual-only, dollar-neutral slow
reversal portfolio. It is not the closed 14-day idiosyncratic momentum lineage,
the failed weekly time-series trend ensemble, or a funding-carry strategy.

A recent working paper reports cross-sectional reversal at 8–10 week horizons.
That is motivation, not validation; this implementation freezes one simple
8-week specification and demands independent economic survival.

## Data boundary

- DEVELOPMENT input is exactly checksummed B24 TRAIN daily cache SHA-256
  `f4df986f0cbe971fe957f884f96631af7330c5b266361fb995d1f6357e127e22`.
- Warmup is calendar 2020. Economic scoring is 2021-01-04 through the final
  flatten at the 2024-12-31 execution open.
- B24 VALIDATION 2025 and B10 VALIDATION are consumed and prohibited; neither is
  loaded or used. TEST and CONFIRMATION remain sealed.
- Calendar 2026 Binance USD-M public history is the predeclared temporal
  SELECTION candidate and must not be acquired or opened unless DEVELOPMENT
  passes and a human explicitly authorizes that exact evaluation.
- Existing future-universe metadata and residual survivorship conditioning are
  disclosed. Membership is used point-in-time; future availability may not be
  consulted to admit a symbol.

## Frozen candidate

At each UTC Monday execution open, using only closes and volume already complete:

1. require current point-in-time membership, at least 120 prior daily closes,
   complete signal inputs, and prior 28-day median quote volume of $10 million;
2. calculate return from 63 calendar days before the rebalance through 7 days
   before it, deliberately skipping the most recent week;
3. retain the causal top half of eligible symbols by trailing 56-day realized
   volatility;
4. long the bottom return quartile and short the top return quartile, with at
   least two symbols per side;
5. open one equal-weight, dollar-neutral cohort with 12.5% gross capital and
   hold it exactly 56 days; eight weekly cohorts can overlap;
6. aggregate cohorts, cap each symbol at 10% absolute weight, and scale down only
   the larger side until long and short gross are equal. Never scale up.

Reference capital is fixed at $100,000; maximum gross is 100%, target net is
zero, profits are not reinvested and leverage cannot rescue a result. Quantities
remain fixed within each cohort. Cohorts and opposite deltas net at the account
before turnover is charged.

## Execution, funding and capacity

- Fill at the cache's causal `execution_open` (00:30 UTC) after the Monday
  decision; mark price PnL open-to-next-open.
- Funding before a rebalance fill belongs to old quantity and funding after it
  belongs to new quantity. Missing scheduled funding or execution data while a
  position is live fails closed.
- Baseline all-in cost is 10 bps per dollar of position delta; adverse is 20 bps.
- Each netted delta must be at most 0.25% of the prior 28 completed days' median
  quote volume. The fill day's volume and future volume are prohibited.
- Final positions are flattened at the 2024-12-31 execution open and charged.

## Immutable DEVELOPMENT floors

All must pass for one candidate:

- baseline and adverse net PnL positive;
- baseline fixed-capital annualized return at least 8%, adverse at least 5%;
- baseline daily Sharpe at least 0.80 and profit factor at least 1.10;
- maximum drawdown no more than 15%;
- both chronological halves, at least 3/4 years and at least 10/16 quarters
  positive after baseline costs;
- leave-best year and leave-best symbol PnL remain positive;
- no symbol contributes more than 35% of positive symbol PnL;
- at least 500 nonzero cohort allocations;
- zero-funding ablation retains at least 80% of positive baseline PnL;
- exact signal inversion loses before costs;
- an extra seven-day signal delay remains positive in both halves after adverse
  costs;
- no capacity breach, conservative scalable capital at least $500,000, maximum
  gross at most 100% and maximum absolute net exposure at most 1%;
- daily/component ledger reconciles below $0.01 and every live observation is
  valid.

Failure closes the family without opening 2026. Passing freezes the candidate,
engine, costs, floors and a 2026 acquisition allowlist, then stops for human
authorization. No result can modify this contract.

The first frozen replay failed closed on a missing next execution price while six
positions were live. No performance floor was evaluated and 2026 remains
unacquired. See `artifacts/results/m03_lineage_012_slow_reversal_checkpoint.md`.

## Independent reproduction

`independent_cross_agent_reproduction = PENDING`.

## Source

- https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6703498
