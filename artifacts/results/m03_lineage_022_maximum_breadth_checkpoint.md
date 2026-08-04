# Lineage-022 — maximum-breadth momentum, closed NO_PASS

Date: 2026-08-02. Agent: Claude Code.
Contract `b994591854d8ee08a9401a299a06e01713ec5c3284e1d5553450c30829a01c9d`,
predeclared and committed before any Lineage-022 number was computed.
Split touched: B24 TRAIN only. No 2026 data acquired, opened or inferred. Freeze
`cb5fe635…` untouched. Result `696f4cc3…`; gate power `e3967438…`.

## Verdict: NO_PASS on 4 of 5 predeclared criteria

| Predeclared criterion | Target | Lineage-021 | Lineage-022 | |
| --- | --- | --- | --- | --- |
| 1. All twenty L021 floors pass | all | 20/20 | **20/20** | PASS |
| 2. Median 154-day annualised | ≥ 5% | 3.47% | **2.93%** | FAIL |
| 3. Negative 154-day windows | < 20% | 30.1% | **31.4%** | FAIL |
| 4. Ex-best-year annualised | ≥ 5% | 4.34% | **3.70%** | FAIL |
| 5. Gate power at size ≤ 2% | > 13.7% | 13.7% @ 1.2% | **14.4% @ 5.9%** | FAIL |

Three of the four failing criteria are also *worse* than the candidate
Lineage-022 was built to replace. Partial improvement was predeclared as
failure, so the lineage closes and Lineage-021 remains the standing candidate.
No criterion was edited after observation and no floor was relaxed.

## Breadth delivered exactly what theory predicted

Deleting `legs_per_side` in favour of demeaned linear-rank weights over every
eligible symbol improved every risk-adjusted and capacity measure:

| | L021 | L022 |
| --- | --- | --- |
| Daily Sharpe | 1.153 | **1.232** |
| Daily profit factor | 1.240 | **1.261** |
| Max drawdown | 8.37% | **7.43%** |
| Min margin buffer | 37.8x | **42.7x** |
| Baseline costs | $5,684 | **$4,698** |
| Gross traded notional | $6.20m | **$5.22m** |
| $1m baseline annualised | 6.03% | **6.22%** |
| $1m adverse annualised | 5.13% | **5.32%** |
| $1m adverse positive years | 4/5 | **5/5** |
| $100k → $1m decay | 1.25 pp | **0.14 pp** |

Rank weighting also *reduced* turnover by 16%, because smooth weight changes
net down more completely across fourteen overlapping vintages than discrete
top-four membership flips. Only four symbol-days hit the per-symbol liquidity
bound at $100k, so the no-redistribution rule cost almost nothing at that size.

## Why it still failed

Absolute return fell 12.6%, from 7.28% to 6.36%. The Sharpe gain was +6.9%. A
distribution that shifts left faster than it narrows has a worse median, so
median 154-day return fell from 3.47% to 2.93% and the negative-window fraction
rose. The fundamental law was not violated; it simply bought less than the
concentration cost.

## The decisive finding: breadth cannot fix time concentration

2023's share of baseline PnL is **53.1% under Lineage-021 and 54.3% under
Lineage-022**. Spreading from eight positions to the whole eligible universe
moved it by roughly one point.

This is the generalisable result. The 018–022 family's dependence on a single
year is **temporal regime dependence, not cross-sectional diversification
failure**, and no amount of cross-sectional breadth can repair it. Lineages 018
through 022 have now individually fixed venue replication, target-venue
economics, executable capacity, netted execution, drawdown and breadth — and the
one-year dependence survived all of them untouched.

Ex-2023 the family earns roughly 4% annualised at Sharpe below 0.9. That is the
honest description of seven-day cross-sectional crypto momentum in this sample,
and it is why no gate built on a five-month holdout can validate it.

## Opinion and next priority

Further cross-sectional machinery on this signal is now evidenced, not merely
suspected, to be a dead end for the binding problem. I would not spend another
lineage on it, and I would not spend the 2026H1 holdout on Lineage-021 either:
13.7% power against a candidate whose median year misses its own floor.

The remaining defensible direction is combination across *mechanisms* rather
than across symbols. Different edges peak in different regimes, so a portfolio
of weakly correlated mechanisms attacks time concentration directly, which
breadth provably cannot. The project has closed several lineages that were
economically positive but failed a single structural floor — Lineage-005 carry
(+3.50%, 5/5 years, failed risk architecture), Lineage-015 (+9.77%, failed
Sharpe/PF/capacity), Lineage-018 (+8.61%, Sharpe 1.27, failed only Bybit
capacity, and its capacity failure is now known to be repairable by the netted
sliced execution built in Lineage-020).

That is a real hypothesis with a real prior, but it would reopen closed lineages
and needs a human decision on direction before it consumes effort. Recorded in
`PROJECT_STATE.md` as the next priority; not started.
