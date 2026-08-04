# Industrial screening of this panel has zero predictive power

Date: 2026-08-02. Agent: Claude Code. B24 TRAIN only. No 2026 data acquired,
opened or inferred. Freeze `cb5fe635…` untouched. No Demo call, no persistent
process, no capital.
Results `b9fc61cf…` (screen), `9e5aa679…` (reality check), `da2a9544…`
(walk-forward), `f5cf4114…` and `60339ba8…` (engine replays of the winner).

## What was tried

Twenty-four lineages had searched one signal family — cross-sectional price
momentum. The panel carries daily high, low and quote volume, sixteen intraday
bars and funding, almost none of it ever used to predict anything. So instead of
hand-crafting a twenty-fifth lineage, this screened **eighteen signal families
across five lookbacks, ninety configurations**, each causal, each with an ex-ante
economic rationale recorded beside it, hold fixed at 5 days so the proxy's
turnover bias could not distort the cross-signal comparison.

## The apparent discovery

`RANGE_POS` — position inside the 28-day high-low range — topped the screen at
Sharpe 1.220 against raw momentum's 0.848, and it looked like a plateau rather
than a peak: RANGE_POS at lookbacks 28, 14 and 60 took three of the top four
places, and `MOM_RISK_ADJ`, an independent normalisation of the same idea, took
third and fifth.

Through the full engine at hold 5 it looked better still: **11.10% annual at
Sharpe 1.623**, against Lineage-024's 9.79% at 1.189, with drawdown 7.37%, adverse
10.05%, zero-funding retention 92.1% and an inversion that lost $63,217. On the
risk-honest gross rule it supported **0.40 for 9.10% annual** against Lineage-024's
0.30 for 6.13% — a 49% improvement at *lower* p95 drawdown and lower breach
probability.

That would have been the best candidate this project has produced.

## It does not survive, and the way it fails matters

**Reality check over the screen: p = 0.3237.** The ninety configurations behave as
**70.9 effective independent tries** — far less correlated than assumed, because
the eighteen families genuinely are economically distinct. The null maximum
|Sharpe| across the screen averages 1.134 with a 95th percentile of 1.562, and
RANGE_POS's 1.220 sits inside that. The winner does not clear a best-of-ninety
null.

The decisive test does not need sealed data. **Would the screen, run blind on the
first years, have chosen something that then worked?** Select on 2020-01-01
through 2022-12-31, evaluate on 2023 onward, declared before reading anything:

| | In-sample 2020–22 | **Out-of-sample 2023–24** |
| --- | --- | --- |
| Screen's blind pick, `DISTANCE_HIGH` L=60 | +1.392 | **−0.252 (−5.90% annual)** |
| Incumbent control, best `MOM` L=28 | +1.042 | **+0.497 (+12.74% annual)** |

- Sign agreement among the top ten in-sample: **5 of 10**.
- Rank correlation of in-sample and out-of-sample Sharpe across all ninety:
  **−0.016**.
- Across all ninety, **45 have positive out-of-sample Sharpe — exactly half — with
  mean −0.040**.

**In-sample Sharpe carries no information about out-of-sample Sharpe on this
panel.** The blind procedure picks a loser while the incumbent it was built to
beat earns 12.74%. RANGE_POS_28 does survive out-of-sample (+0.953, +19.92%), but
it ranked second in-sample, so no blind rule would have selected it. Its survival
is a lucky draw from a procedure with zero skill, not evidence.

**`RANGE_POS` is withdrawn. It is not a candidate and must not be promoted.**

## What the failure teaches

The screen mean is zero, but the trend-shaped families are not distributed like
the rest:

| Family | Mean OOS Sharpe | Positive |
| --- | --- | --- |
| `MOM_RISK_ADJ` | **+0.468** | 3/5 |
| `RESID_MOM` | +0.367 | 4/5 |
| `MOM` | +0.321 | 3/5 |
| `RANGE_POS` | +0.270 | 4/5 |
| `DISTANCE_HIGH` | **−0.373** | 1/5 |

`DISTANCE_HIGH` is the only clearly bad family and it is exactly what the blind
screen chose. It is a *level* — how far price sits below its high — not a
normalised trend, and levels do not generalise here.

This is a post-hoc grouping and is recorded as a lead, not as evidence. Two things
in it are worth a future predeclared test rather than a claim now:
`MOM_RISK_ADJ` at lookback 14 has the highest out-of-sample Sharpe of anything
screened (**+1.178, +25.31% annual**), and `MOM` at lookback 14 — the exact
lookback Lineage-024 uses — is the best of its own family out-of-sample (+0.993,
+24.42%) against +0.339 for Lineage-021's lookback of 7. The horizon map that
chose 14 saw all five years, so this is consistent with that choice rather than
independent of it.

## Consequences

- **Industrial screening of this panel does not work and should not be repeated.**
  Ninety configurations, five years, forty symbols: the sample cannot separate
  eighteen families. Adding more families makes it worse, not better.
- **Lineage-024 stands unchanged** as the standing candidate at a risk-honest
  6.13% on gross 0.30. Nothing here displaces it.
- The twenty-four lineages of hand-crafted trend variants look better in hindsight
  than a broad screen would have: the incumbent family is the one that generalises
  walk-forward, and the screen's own winner does not.
- Future signal work on this panel needs either genuinely new data, or a
  predeclared single hypothesis tested walk-forward from the start — not a ranking
  over a wide family read at the end.
