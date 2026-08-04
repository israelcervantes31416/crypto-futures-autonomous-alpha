---
id: btc-execution-universe
type: lineage
status: closed-no-pass
updated: 2026-08-03
sources:
  - artifacts/freezes/m03_lineage_032_btc_directional_development_contract.json
  - artifacts/results/m03_lineage_032_btc_directional.json
  - data/derived/btc_sensors/acquisition.manifest.json
  - data/derived/btc_sensors/btc_features.manifest.json
---

# BTC execution universe — Lineage 032

The operator redirected execution to BTCUSDT, with ETHUSDT second, keeping the wide panel
as an **information** universe. Implemented literally, and deliberately **not** as a
reduction of [[Lineage 028 - State Dependent Hold]] — a cross-sectional rank is undefined
with one instrument, so nothing was carried over: no top-k, no legs, no dollar neutrality,
no tercile hold table.

| | |
|---|---|
| **execution universe** | BTCUSDT (only instrument sized), ETHUSDT built but not traded |
| **information universe** | the frozen 40-symbol panel, as causal sensors of BTC state |
| **architecture** | 59 causal features, three families, targets at six horizons |
| **targets** | forward return, realised volatility **and favourable/adverse excursion** — a distribution, not a direction |

## Three sensors the project never had

Acquired public and checksum-verified: **`metrics`** (5-minute open interest plus
top-trader long/short by position size, overall account ratio, taker volume ratio),
**`premiumIndexKlines`** (the perpetual basis), **`fundingRate`** (exact realised 8-hourly
funding). 2772 + 122 + 122 objects verified.

**Liquidations are not publicly archived** — `liquidationSnapshot` 404s on every date
probed — so the mandate's fourth named sensor is unavailable. Funding and top-trader
positioning stand in as forced-flow proxies and the substitution is declared, not
approximated.

## The clause that makes the result honest

BTC went from roughly $7k to $94k across this sample, so **any** long-biased rule looks
excellent in it. The benchmark is therefore buy-and-hold the perpetual — funding drag
included — scaled to the same bootstrap drawdown budget, and **not** L028's 9.24%. Alpha
against BTC with t ≥ 2.0 was a predeclared confirmatory.

## Result: `NO_PASS` on all three variants

At equal p95 bootstrap drawdown budget:

| book | exposure | annual | p95 DD | return/p95 | alpha | alpha t |
|---|---|---|---|---|---|---|
| buy-and-hold perp | 0.04 | 1.16% | 7.04% | 0.165 | **−0.39%** | −18.06 |
| trend long/flat (100d MA) | 0.10 | **2.95%** | 9.65% | 0.306 | +1.26% | +0.83 |
| V1 model, long only | 0.06 | 2.69% | 7.97% | **0.338** | +1.25% | +0.80 |
| V2 model, long/short | 0.04 | 1.06% | 9.69% | 0.109 | +0.65% | +0.41 |
| V3 V2 + cost deadband | 0.04 | 1.01% | 9.36% | 0.108 | +0.61% | +0.40 |

Buy-and-hold's alpha being **negative with t = −18** is the sanity check that the
apparatus works: buy-and-hold is pure beta plus funding and cost drag, so the regression
intercept must *be* the drag.

**Fifty-nine features produce alpha indistinguishable from a 100-day moving-average
crossover, and both are indistinguishable from zero.** V1 is marginally ahead on return
per unit of drawdown, and loses on the declared rule.

**The short side fails as predicted.** Long-short earns 1.06% against long-only's 2.69%
at *worse* p95 drawdown. Confirmatory D anticipated it: the sample is one uptrend, so a
short sleeve fitted on it adds variance without return. Long-only is the most valuable
constraint in the lineage.

**Magnitude is uninformative.** The top decile of predictions realises *lower* next-day
returns than the bottom decile (−0.9 bp), calibration slope +0.057, monotonicity +0.228.
The mandate's central architectural ask — size by magnitude and confidence — is not
supported on this instrument and sample. Confidence weighting has nothing to weight.

## What the features do say

The model is not noise. Five coefficients are stable in sign across every refit and each
has a standard economic reading:

- **`BREADTH_MA21` −0.302, sign agreement 1.00.** Broad breadth predicts *lower* BTC
  forward return — breadth extremes mark euphoria. An information-universe sensor doing
  exactly what the mandate hoped one would.
- **`FUNDING_21` −0.254, sign 1.00.** Crowded longs pay funding and then underperform.
- **`TOPTRADER_LS` −0.165, sign 0.95.** Even top-trader positioning is contrarian.
- **`MEAN_CORR_21` −0.173, sign 0.98.** High cross-correlation is risk-off.
- **`DD_FROM_HIGH_63` +0.221, sign 1.00.** Proximity to the running high predicts continuation.

Signal existence and economic viability are different claims, and this lineage separates
them cleanly.

## The finding that outlives the lineage

**Predictive power collapses between 2021-2022 and 2023-2024, now observed twice with
completely different architectures and feature sets.**

- [[Intraday Panel and Expectancy]] (cross-sectional, 27 features): IC +0.043 → +0.016
- This lineage (BTC directional, 59 features): horizon 5 **+0.110 → +0.000**, horizon 21
  **+0.201 → −0.088**

Two independent architectures with the same temporal signature is more likely a property
of the **sample** than of either model. Two explanations are not distinguished here:
crypto microstructure maturing so inefficiency compressed, or 2021-2022 containing two
enormous directional regimes any state-conditional model can fit while 2023-2024 was a
steadier grind.

**Consequence for everything already in the vault:** any candidate validated on 2020-2024
should be checked for whether its edge concentrates in 2021-2022 before it is believed.
L028's walk-forward Sharpe is 1.419 early and 1.720 late — the *opposite* signature, which
is mild evidence in its favour. See [[Open Questions]].

## Live-eligibility, measured

- **trend long/flat**: 101 days of post-seal history. Live-eligible ~2026-10-12.
- **V1 model**: 315 days — 252 for causal feature standardisation plus 63 for the longest
  feature. Worse than L028's 281. Whether TRAIN-derived standardisation constants could
  replace the trailing window is **not** measured here; the analogous substitution failed
  for the dispersion state in [[Lineage 029 - Dispersion Conditional Overlay]], so it may
  not be assumed.

Neither is registered as an operating candidate in [[Prospective Runtime]], because a
`NO_PASS` book must not be promoted and the runtime's settlement path is the
cross-sectional engine rather than this lineage's single-instrument one.
