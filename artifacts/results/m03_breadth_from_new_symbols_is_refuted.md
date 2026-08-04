# More symbols is not more breadth

Date: 2026-08-02. Agent: Claude Code. B24-equivalent DEVELOPMENT window only.
No sealed split opened; freeze `cb5fe635…` untouched.
Data: public Binance Vision monthly 1d klines, read-only and unauthenticated,
**9,706 files, all checksum-verified, zero mismatches**. No credentials, account,
orders or mainnet surface. Panel `5e460b42…`; results `0c34ae59…`, `dc4a35d1…`.

## The hypothesis

The archive carries **832 USDT perpetuals**. This project has used **40**, with at
most 20 in the point-in-time universe on any day, so twenty-four lineages rest on
roughly 5–10% of what was tradeable, on a panel `DATA_CATALOG` explicitly declares
to carry survivorship conditioning. Under the fundamental law breadth enters as a
square root, so widening from 20 point-in-time names to 150 should move the
information ratio by about 2.7.

Crucially this is not the Lineage-022 experiment. That reweighted the same forty
names and diluted a tail bet with an uninformative middle. Adding *new* names at
constant selectivity makes the tails more extreme, not less.

The acquired panel is **1,827 days × 396 symbols, 289,092 listed symbol-days, mean
158.2 live per day against the old panel's 18.17** — 8.7 times the raw breadth.

## Refuted

Universe built causally as the top N by trailing 20-day median dollar volume,
same 14-day momentum, same 5-day hold, same costs.

| Universe | Legs/side | Sharpe | √(N/20) predicts | Ratio | 2020–22 | **2023–24** |
| --- | --- | --- | --- | --- | --- | --- |
| 20 | 2.0 | 0.430 | 0.430 | 1.00 | 0.261 | 0.721 |
| 40 | 3.8 | 0.521 | 0.608 | 0.86 | 0.506 | 0.550 |
| **60** | 5.5 | **0.567** | 0.745 | 0.76 | 0.594 | 0.524 |
| 100 | 8.8 | 0.337 | 0.961 | 0.35 | 0.465 | 0.080 |
| 150 | 11.9 | 0.278 | 1.178 | 0.24 | 0.398 | 0.015 |
| 250 | 14.7 | 0.210 | 1.520 | **0.14** | 0.398 | **−0.285** |

Sharpe rises to about sixty names and then **collapses**. At 250 it delivers
fourteen percent of what the law predicts, and out-of-sample in 2023–24 it turns
negative. Holding legs fixed at four while growing the pool — which tests whether
the edge concentrates in more extreme tails — is flat rather than rising: 0.530,
0.549, 0.538, 0.539, 0.418, 0.418.

The fundamental law assumes bets that are independent and carry equal information.
Symbols 60 through 396 satisfy neither: they are thinner, more correlated with the
majors than their names suggest, and their momentum signal is weaker and noisier.
Breadth counted in tickers is not breadth counted in independent bets.

## What this validates

**The optimum sits at 40 to 60 symbols, which is essentially where the project
already was.** The 40-symbol panel, adopted long before this test, turns out to be
near the peak of the curve. That is a real validation of an inherited choice rather
than a lucky escape, and it closes the largest apparently-untapped lever in the
project.

Levels here are not comparable to Lineage-024's engine Sharpe of 1.189: this proxy
has no volatility overlay, no account netting and different sizing. Only the
comparison *across universe sizes* is meaningful, which is what the tool was built
to measure.

## A discovery that changes what "more symbols" means

Ranking all 801 currently-listed perpetuals by liquidity **no longer selects
crypto**. Binance USD-M now lists commodity and equity-index perpetuals, and a
naive top-twenty today returns **XAGUSDT (silver), CLUSDT (crude), BZUSDT (Brent)
and SOXLUSDT (semiconductors)**.

This surfaced when the forward prediction log's first entry selected those names.
The entry was discarded and the log restarted against the frozen 40-symbol panel —
initialisation, not revision of committed evidence. The 2020–2024 window used above
predates most of those listings, so the breadth result stands as a crypto result.

But it reframes the question rather than closing it. A genuinely diversifying
universe now exists on the same venue, in a different asset class, with different
return drivers — which is precisely the uncorrelated-mechanism diversification
Lineage-023 sought and failed to find inside crypto. That is a new line, not a
continuation of this one, and it needs its own predeclared contract.

## Consequence

Three levers were named as the remaining ways to change the economics: new data,
forward collection, and more venues or symbols. **The third is now measured and
closed for crypto.** Forward collection has started. Cross-asset perpetuals on the
same venue are the surviving version of the breadth idea and are recorded as the
next candidate line.
