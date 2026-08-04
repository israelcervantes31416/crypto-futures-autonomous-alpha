# Lineage-026 — stop trading where the edge is measurably absent

Date: 2026-08-02. Agent: Claude Code. B24 TRAIN only.
**2026H1 seal untouched; the TradFi carve-out was declined and is recorded as such.**
Contract `fa46dc49775bc163db6ca12d6793d9710782b1b3fe0edff199f72312d2993445`.
Results `0188315c…`, `171cc714…`, `b0b1cf1b…`, `b848b20a…`, `ecf5fc3e…`.

## The reframe that started this

Lineage-024 bets the same size whenever it trades, and the overlay only scales
down in high volatility. Nothing in the system says "this setup is unusually
favourable". So the question became: does anything causal predict *when* the
momentum edge is large, and is the variation big enough to size on?

It is enormous. The realised 5-day tail spread has mean **101 bp** with a standard
deviation of **796 bp**, and `E[x²]/E[x]` is **6,378 bp** against 101 bp for
constant sizing. That ceiling needs foresight and is unreachable, but it settles
that there is a great deal to size on.

Ten causal conditioners were mapped by quintile against the realised spread, with
walk-forward sign transfer required. Three survived: **IDIO_SHARE** (monotonicity
0.97, quintile gap +226.7 bp in-sample and **+503.1 bp out-of-sample**),
LIQUIDITY_STATE and MKT_VOL. The discipline also caught two impostors —
SPREAD_WIDTH and DISPERSION are monotone in-sample but their sign does not
transfer.

## Lineage-025 failed, and the failure was informative

Continuous conviction sizing — multiplier `2 × mean percentile rank` of the three
survivors — **lost to the crude binary overlay on both predeclared tests**:

| | Annualised | Sharpe | Drawdown |
| --- | --- | --- | --- |
| L024 binary overlay | 9.79% | **1.189** | **7.08%** |
| L025 conviction, matched exposure | 10.61% | 1.035 | 10.40% |
| L024 at risk-honest gross 0.30 | **6.13%** | 1.222 | p95 8.76% |
| L025 at risk-honest gross 0.25 | 5.32% | 1.038 | p95 9.02% |

A design error of mine surfaced on the way: I declared average gross preserved by
construction, but preserved it against the *nominal* 0.5 rather than Lineage-024's
*effective* overlay-adjusted 0.539. The first run therefore carried nearly twice
the exposure, and the doubled return was leverage, not skill. Corrected before
drawing any conclusion.

My mechanical explanation was also wrong. I expected the mean-over-stdev ratio to
be flat across quintiles, which would make sizing useless. It is not: for
IDIO_SHARE the ratio runs **0.002 → 0.031 → 0.164 → 0.180 → 0.211**, monotonicity
0.95, because the mean rises two hundredfold while the stdev rises only 1.6 times.
The risk-adjusted edge genuinely improves.

So Lineage-025 failed on construction, not on premise: it averaged a strong
conditioner with LIQUIDITY_STATE, whose ratio monotonicity is only 0.61 and dips at
Q3; it applied a linear map to a sharply non-linear relationship; and it doubled
exposure precisely where variance is highest.

## Lineage-026: the opposite intervention

The measurement says the bottom quintile of idiosyncratic share carries a
risk-adjusted edge of **0.002 — nothing**. So do not trade there. No leverage is
added anywhere; Lineage-024 is otherwise untouched.

| Gate | Annualised | Sharpe | PF | Flat days | WF 2020–22 | WF 2023–24 |
| --- | --- | --- | --- | --- | --- | --- |
| none (L024) | 9.79% | 1.189 | 1.233 | 0 | 0.883 | 1.504 |
| 0.10 | 9.88% | 1.213 | 1.250 | 172 | 0.916 | 1.522 |
| **0.20** | **9.80%** | **1.222** | **1.262** | 305 | **0.911** | **1.543** |
| 0.30 | 9.72% | 1.228 | 1.277 | 427 | 0.892 | 1.571 |

**The walk-forward Sharpe improves in both windows at every threshold tested.**
That is the standard that withdrew RANGE_POS and closed Lineage-025, and this is
the first intervention to pass it. Sharpe is monotone across the whole ladder, so
it is a plateau rather than a knife-edge.

**20/20 floors pass** at the predeclared 0.20 gate: baseline 9.80%, adverse 8.72%,
Sharpe 1.222, PF 1.262, drawdown 7.18%, 5/5 years, **16/19 quarters against
Lineage-024's 15**, zero-funding retention 89.7%, inversion −$55,977, $1m baseline
6.35% and adverse 4.19%, zero capacity breaches.

## The number that matters

At matched risk, under the declared rule that the bootstrapped p95 maximum
drawdown must stay inside the 10% budget:

| | Risk-honest gross | Annualised | Sharpe | p95 drawdown |
| --- | --- | --- | --- | --- |
| Lineage-021 | 0.35 | 5.12% | 1.156 | 9.49% |
| Lineage-024 | 0.30 | 6.13% | 1.222 | 8.76% |
| **Lineage-026** | **0.35** | **7.08%** | **1.245** | 9.84% |

**+15.5% over Lineage-024 and +38% over Lineage-021, at the same risk** — and the
gain comes from a higher Sharpe supporting more gross inside an unchanged drawdown
budget, not from taking more risk.

## Costs and honest status

**Dispersion-regime dependence is the price.** The gate makes the system explicitly
dependent on cross-sectional dispersion, and 2022 falls from $3,053 to **$588**
because a correlated bear market is exactly when the gate stands down. That is the
design working as intended, and it concentrates the strategy further into
dispersion-rich regimes rather than diversifying it. At $1m under adverse costs the
drawdown is 11.22% against Lineage-024's 10.21%.

**TRAIN-informed in two rounds.** The gate variable came from a ten-conditioner map,
and after conviction sizing failed the survivors were re-ranked on ratio
monotonicity rather than mean monotonicity. The 0.20 threshold is the quintile
boundary the map was measured on. This is the same epistemic standing as the
Lineage-021 overlay and the Lineage-024 horizon — not a clean out-of-sample result,
and not presented as one. The strongest thing in its favour is that the
walk-forward improves in both windows at every threshold, which no previous
intervention managed.

## Standing

Lineage-026 becomes the standing candidate. The forward prediction log should be
repointed at it, and its contract is the one a Lineage-026 selection freeze would
have to name. The 2026H1 seal stays closed by human decision and cross-asset
remains documented as a future opportunity only.
