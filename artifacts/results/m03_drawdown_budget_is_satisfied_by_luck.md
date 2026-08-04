# The 10% drawdown floor is satisfied by a lucky path, not by risk control

Date: 2026-08-02. Agent: Claude Code. B24 TRAIN only. No 2026 data acquired,
opened or inferred. Freeze `cb5fe635…` untouched. No Demo call, no persistent
process, no capital.
Results `84641548…` (gross ladder), `e2172f54…` (bootstrapped drawdown by gross).

## What I set out to do, and why it was wrong

Lineage-024 draws down 7.08% against a frozen 10% floor, and every lineage since
018 has run at 50% gross — a number set for a different candidate and never
re-derived. That looked like a third of the risk budget going unused, and gross is
the one lever that converts unused risk budget into return without touching the
signal.

Taking the largest gross on a pre-set ladder at which all twenty floors still
pass gives **0.70**, worth **13.28% annually against 9.79%**, with drawdown 9.99%
sitting just inside the floor. That is a 36% return improvement for no change to
the signal, and it is wrong.

## Why it is wrong

The frozen floor tests the maximum drawdown of **one realised five-year path**.
The maximum of a single path is a downward-biased estimate of what the next five
years can produce, so sizing to it means sizing to luck.

A stationary bootstrap over the daily PnL, with 20-day blocks so the volatility
clustering that actually drives drawdown survives resampling:

| Gross | Annual | Realised DD | Bootstrap p95 DD | **P(five-year path breaches 10%)** |
| --- | --- | --- | --- | --- |
| 0.50 (frozen) | 9.79% | 7.08% | 14.80% | **30.6%** |
| 0.60 | 11.56% | 8.53% | 17.78% | 53.9% |
| 0.70 | 13.28% | 9.99% | 20.34% | **71.8%** |
| 0.80 | 14.83% | 11.47% | 23.10% | 88.8% |

**At the frozen gross, unchanged, Lineage-024 already has a 30.6% chance of
breaching the drawdown floor over a five-year path.** The 7.08% it reports is a
fortunate draw. Raising gross to 0.70 would have taken that to 71.8%. The
hypothesis is dead and the proposal is withdrawn.

## This applies to the whole lineage series, not just my proposal

Lineage-021, at the same frozen 50% gross, has a **20.6%** breach probability
against a realised drawdown of 8.37%. Every candidate this project has promoted
cleared the drawdown floor on a single path while carrying a one-in-five to
one-in-three chance of violating it in operation.

That is a governance defect, not a candidate defect. The floor as written tests a
realisation; risk control requires testing a distribution.

## The honest operating points

Declared rule, fixed before any number was read: the operating gross is the
largest on the ladder whose **bootstrapped 95th-percentile** maximum drawdown
stays inside the 10% budget.

| | Frozen gross 0.50 | Risk-honest gross | Annual | Sharpe | p95 DD |
| --- | --- | --- | --- | --- | --- |
| Lineage-021 | 7.28% | **0.35** | **5.12%** | 1.156 | 9.49% |
| Lineage-024 | 9.79% | **0.30** | **6.13%** | 1.222 | 9.17% |

Two things follow.

**Headline returns are overstated by 30–37%.** A risk-honest deployment of
Lineage-024 earns roughly 6.1%, not 9.79% and certainly not the 13.28% the naive
budget derivation suggested.

**Lineage-024's advantage survives and strengthens.** Compared at matched risk
rather than matched gross, it earns 20% more than Lineage-021 (6.13% against
5.12%) at a *lower* p95 drawdown (9.17% against 9.49%) and a higher Sharpe (1.222
against 1.156). The horizon result is robust to being priced honestly.

One caution against Lineage-024: its realised drawdown understates its
distribution more than Lineage-021's does — 7.08% realised against a 14.80% p95,
versus 8.37% against 13.52%. Faster rebalancing buys more exposure to clustered
stress, so it needs a lower gross to reach the same risk, which is exactly what
the derived operating points show.

## Consequences

- The gross fraction should be derived from a distributional risk rule, not
  inherited. At 0.30 for Lineage-024 the breach probability is 2.9%.
- `maximum_drawdown_fraction` should be restated against a bootstrapped quantile
  rather than the realised path before any candidate is promoted on it. Together
  with `one_million_zero_capacity_breaches`, which the causal audit showed to be a
  tautology, two of the twenty floors do not currently test what they claim.
- The economic case for operating anything here is weaker than the headline
  numbers implied: roughly 6% annual at a genuinely controlled 10% drawdown
  budget, on a candidate whose selection-adjusted p is 0.030 to 0.083.

Neither floor is changed here. Restating a frozen floor is a governance act, and
the frozen contracts stand until that is done deliberately and disclosed.
