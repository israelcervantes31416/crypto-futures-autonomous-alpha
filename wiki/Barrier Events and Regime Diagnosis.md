---
id: barrier-events-and-regime-diagnosis
type: lineage
status: closed-no-pass
updated: 2026-08-03
sources:
  - artifacts/results/m03_predictability_regime_diagnosis.json
  - artifacts/results/m03_lineage_033_barrier_events.json
  - artifacts/results/m03_lineage_033_barrier_engine.json
---

# Barrier events, and the degradation I retracted — Lineage 033

Two pieces of work. The first withdraws a claim I made; the second builds the event
architecture and refutes it narrowly.

## The 2023-2024 collapse was my own over-read. Retracted.

I reported that predictive power collapsed between 2021-2022 and 2023-2024, that it had
been seen twice with independent architectures, and that therefore every candidate
validated on 2020-2024 — including [[Lineage 028 - State Dependent Hold]] — should be
treated as suspect. Six predeclared tests say otherwise.

**The decisive number.** The early-window IC of +0.110 has a 95% block-bootstrap interval
of **[−0.012, +0.221]**. It does not exclude zero, and it **overlaps** the late window's
[−0.134, +0.137]. There was never a measured degradation to explain.

| test | result |
|---|---|
| **T2 concentration** | dropping 10% of days destroys **91%** of the early IC. It was a handful of days. |
| **T6 transplant** | in-sample IC 0.436 early / 0.160 late against **out-of-sample 0.027**, with coefficient cosine similarity 0.86. The coefficients never changed; the fit was never real. |
| **T4 data** | coverage went 0.843 → **0.968** and live symbols 16.95 → **20.00**. The data got *better*. Deterioration refuted outright. |
| **T5 buckets** | 2023 was fine (+0.079, +0.128); only 2024 is negative. A *fixed* trend signal swings +0.226 → **−0.475** across half-years. |
| **T3 volatility** | BTC vol 0.743 → 0.489. A constant IC would earn a third less late — real, but secondary. |

**Answer: concentration plus specification. Not regime, definitively not data.**

**The error was mine and it is worth naming.** I compared whether *each half* was
individually significant instead of testing whether their **difference** was. Those are
different questions and only the second supports a claim of degradation. The threat I
raised against L028 is **withdrawn** — its walk-forward Sharpe of 1.419 early and 1.720
late stands untouched.

**Durable rule added:** any comparison of two sub-window ICs must bootstrap the difference.
See [[Open Questions]].

## The event architecture: built, and narrowly refuted

L032 regressed the conditional *mean*; the diagnosis showed it was fitting noise. So the
reframe: `expectancy = P(hit +u before −d)·u − P(hit −d before +u)·d − cost`. A
first-passage problem with a known asymmetric payoff, an explicit abstention region, and
duration as an output.

### Three things genuinely new

- **First-passage labels resolved on the intraday path.** Daily high/low cannot say which
  barrier was touched first when both are breached in one day; 15-minute bars can. **Zero
  ambiguous bars across 1795 campaigns**, so the conservative adverse-resolution rule never
  had to be invoked and the labels are clean.
- **The first engine in this project with a real stop and target**, exiting on the move
  rather than at a fixed horizon. Reusable, and costed identically to every other lineage.
- **Unconditional barrier structure measured before any model existed** — the cheap step
  that stops a conditional model being built on sand.

### Unconditional: tight barriers lose, tails sit at breakeven

| config | P(up first) | days held | net/day | edge over breakeven |
|---|---|---|---|---|
| 1σ×1σ | 0.509 | 1.43 | **−6.61 bp** | −1.55 pp |
| **2σ×2σ** | 0.473 | 3.41 | **+14.94 bp** | +4.65 pp |
| 2σ×1σ (tail) | 0.338 | 2.28 | +0.72 bp | +0.13 pp |
| 3σ×1.5σ (tail) | 0.282 | 3.37 | +9.52 bp | +0.07 pp |

Tight barriers **lose 24% annualised to cost**. The asymmetric tail-hunting configs sit
almost exactly at their own breakeven — which is what an efficient market with drift looks
like. Only 2σ×2σ has real structure, and **its +54.6% always-on figure is BTC's drift
recaptured, not alpha**: BTC compounded at ~66% across this sample.

### Conditional: the model is anti-predictive

- **AUC 0.4856** — below one half.
- **Brier 0.2908 against 0.2486** for ignoring every feature and predicting the base rate.
- **Reliability curve inverted**: the bin called 0.282 came in at 0.566 observed; the bin
  called 0.833 came in at 0.534.

`P(target before stop)` is not predictable from these 32 features at this horizon. And
abstaining on 27% of days *lowered* return 1.08% → 0.86% — it was selecting days at
random, which is exactly what an anti-predictive probability produces.

### The stop does not earn its keep, and the mechanism is instructive

| policy | annual | p95 DD | return/p95 | alpha t |
|---|---|---|---|---|
| P0 always-on barrier | 1.08% | 7.24% | 0.150 | −0.04 |
| P1 conditional long | 0.86% | 6.71% | 0.129 | +0.04 |
| P2 conditional long/short | 0.88% | 7.05% | 0.125 | +0.44 |
| buy-and-hold (L032) | 1.16% | 7.04% | **0.165** | −18.06 |
| trend long/flat (L032) | 2.95% | 9.65% | **0.306** | +0.83 |

**Worse than both benchmarks.** The mechanism: barriers scaled in units of trailing
volatility are correct for keeping labels balanced across regimes and **wrong for testing
tail truncation**. A 2σ stop is loosest exactly when volatility is highest, so the loss
distribution in *percent* terms is not truncated at all — the worst campaign lost **13.63%**
of notional, which is 2σ of a 6.8%-vol day. **The benefit I was testing for was designed out
of the experiment by the same choice that made the labels well-behaved.** That names the
next test precisely: fixed-percentage barriers truncate the percent tail; vol-scaled ones do
not.

## A false claim in my own artifact, corrected

I stated this run used a 64-day warmup via intrinsic normalisation. **It did not.** The
code selected feature *names* that are intrinsically dimensionless but read their *values*
from the already z-scored matrix, so the 315-day warmup is still in force. The design is
specified and would reach 64 days, but it is not implemented and its equivalence cannot be
demonstrated on a model with no skill — "the intrinsic version matches" would be two ways
of predicting nothing. The warmup question stays **open**, now with a concrete design.

## Narrow conclusion only

**Refuted:** P(target before stop) at 10 days with vol-scaled 2σ barriers, predicted from
these 32 features, sized by expectancy. **Not refuted:** event framings generally,
fixed-percentage barriers, other horizons, other feature families, or BTC specialisation.
The instruction to keep conclusions narrow applies to my own results here exactly as it did
to [[BTC Execution Universe]].
