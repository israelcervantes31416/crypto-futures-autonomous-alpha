# The search cannot terminate in a validated candidate — and why that is the answer

Date: 2026-08-02. Agent: Claude Code. B24 TRAIN only. No 2026 data acquired,
opened or inferred. Freeze `cb5fe635…` untouched. Results `eed74389…`,
`a199645b…`.

## Two falsifications run before concluding

**Hidden market beta — REFUTED.** The book is dollar-neutral but nothing makes it
beta-neutral, and the yearly pattern looked like net long exposure: 2022 was
crypto's bear year and the strategy's second-worst, 2023 its recovery and the
strategy's best by 3–9x. Regressed against a tradeable equal-weighted market
portfolio the beta is $128, 0.1% of capital, t = 0.69, R² = 0.03%; against BTC it
is $345, t = 1.39, R² = 0.11%. The intended ex-ante beta spread of winners minus
losers is **negative** (−0.045, positive on only 42.2% of days).

The by-year table settles it. In 2021 the market returned **+353.9%** and the
strategy earned $3,617; in 2022 the market fell **81.3%** and it earned +$2,016.
A long-beta book would have made 2021 its best year by a wide margin. Lineage-021
is genuinely market-neutral and 98.7% of its PnL is market-residual. The
hypothesis was mine and it is wrong.

A methodological correction came with it. The frozen overlay's market series is
the cross-sectional median of daily **log** returns, which is correct for
measuring dispersion but is not any portfolio's return: its level is dominated by
volatility drag at these volatilities. It sums to −1.575 over 2021 while BTC
returned +0.454 in logs. Beta must be measured against simple portfolio returns,
and the first version of this diagnostic did not, so its output was discarded.

**Selection bias — CONFIRMED, and it is decisive.** Lineage-021 is the survivor of
23 predeclared lineages. Its DEVELOPMENT Sharpe is 1.153 over 4.67 years, so
t = 2.49 and the naive one-sided p is 0.0063. Under a zero-alpha null where the
best of K tries is kept:

| K tries | E[max t] | Selection-adjusted p | |
| --- | --- | --- | --- |
| 1 | 0.00 | 0.0064 | significant |
| 10 | 1.54 | 0.0623 | suggestive |
| **23** | 1.93 | **0.1366** | **suggestive** |
| 50 | 2.25 | 0.2718 | indistinguishable from luck |
| 100 | 2.51 | 0.4719 | indistinguishable from luck |

K = 23 counts lineages. Each contained variants, so the effective K is higher and
the true adjusted p sits above 0.14.

## The arithmetic that ends the search

To clear 5% after adjusting for K = 23, a Sharpe of 1.153 needs **t ≥ 2.84, which
is 6.1 years of clean out-of-sample data**. The entire unconsumed public holdout
is **0.42 years**. The shortfall is roughly fifteen-fold.

This is not a statement about Lineage-021. It is a statement about the search
itself, and it has a property the project has never recorded:

> **Every additional lineage raises K, which raises the bar that its own survivor
> must clear. The search is self-defeating. Its expected value from here is
> negative.**

Lineages 022 and 023 are worked examples. Both were predeclared honestly, both
were run, both closed `NO_PASS`, and both raised K. Neither could have produced a
validated candidate even had it passed, because passing DEVELOPMENT is not what
is missing — clean data is.

## What this session did and did not change about the candidate

Everything attempted either strengthened Lineage-021 or failed to dent it:

- Independently reproduced from contracts alone, 20/20 floors, +2.24% baseline.
- Breadth dilutes it — the edge is in the tails (Lineage-022).
- A carry sleeve adds a funding coupon, not price alpha, and lowers pure price
  alpha from 6.38% to 5.12% (Lineage-023).
- The signal is stable in all five years; the tail spread excluding 2023 (+212 bp)
  exceeds 2023's own (+185 bp).
- It is not funding-driven (87.7% zero-funding retention).
- It is not market beta (R² 0.03%).
- The exact inversion loses $40,705.

Nothing found a flaw. That is meaningful evidence a pure-noise survivor would be
unlikely to produce, and it is not captured by the t-statistic — cross-venue
replication, a losing inversion, funding independence, market neutrality and an
independent cross-agent reproduction are qualitative updates in its favour.

But it remains a Sharpe-1.15 strategy whose median year returns 3.4%, whose median
five-month window returns 3.47% annualised, and which is negative in 30.1% of
five-month windows.

## Recommendation

**Stop the lineage search.** It cannot deliver what it is being asked for, and
each iteration makes the standard harder. No further DEVELOPMENT work on this
family changes the decision.

**Do not spend 2026H1.** At 13.7% power it would most likely return an
uninformative `NO_PASS`, and even a `PASS` adds 0.42 years against a 6.1-year
requirement. Consuming it would destroy the last clean historical evidence for
almost no information.

**The only remaining source of clean data is forward time.** Shadow or paper
operation at zero or minimal risk accumulates genuinely out-of-sample evidence at
one year per year, with no selection conditioning at all, and it simultaneously
tests the things a bar backtest cannot: order book, partial fills, latency,
outages, funding settlement and exchange behaviour. That requires explicit human
authorization for persistent processes, which has not been granted and is not
assumed here.

That is the real gate. It is a business decision about whether a market-neutral,
independently reproduced, cost- and capacity-validated Sharpe-1.15 crypto alpha
with a suggestive but unproven selection-adjusted p-value is worth operating at
small size to find out — not a research question that more backtesting can answer.

## What forward evidence can and cannot deliver

The same arithmetic applies to shadow operation, and it must not be oversold.
Forward data accrues at one year per year, so reaching t ≥ 2.84 at Sharpe 1.15
would take about **six years of shadow running**. Shadow trading will not prove
this strategy statistically on any useful timescale.

What it resolves quickly is different, and is exactly what a bar backtest cannot
touch:

| Question | Time to answer |
| --- | --- |
| Does the data path and scheduling work at all | days |
| Do real fills match the 16-slice model, and at what slippage | weeks |
| Does realised participation stay inside the 2% cap | weeks |
| Funding settlement, partial fills, reconciliation to the cent | weeks |
| Outages, API limits, delistings, emergency exits | months |
| Is live PnL in the same distribution as the backtest | months |

So the honest decision is not "operate once proven". It is: **operate at a size
where being wrong is survivable, treat the first months as operational validation
rather than statistical proof, and accept that the statistical question stays
open for years.** Anyone who expects a shadow run to settle whether the alpha is
real has misread the arithmetic above.

If that trade is unattractive, the correct action is to shelve the line rather
than generate a twenty-fourth lineage, because another lineage lowers the
adjusted significance of whatever survives it.
