---
id: lineage-029-dispersion-conditional-overlay
type: lineage
status: closed-no-pass
updated: 2026-08-03
sources:
  - artifacts/freezes/m03_lineage_029_dispersion_conditional_overlay_development_contract.json
  - artifacts/results/m03_lineage_029_dispersion_conditional_overlay.json
  - artifacts/results/m03_live_eligible_state_rule.json
---

# Lineage 029 — dispersion-conditional volatility overlay

## Question

The 28d/60%/0.25 market-volatility overlay was fitted on
[[Lineage 021 - Volatility Managed Momentum]], whose book traded every single day.
[[Lineage 026 - Idiosyncratic Gate]] and [[Lineage 028 - State Dependent Hold]] then
added a dispersion state that already stands the book down 734 of 1826 days, and
nobody re-examined the overlay in its presence. On
[[Lineage 024 - Horizon Ridge]] it cost **6.3 points of annual return**. PROJECT_STATE
carried it for three lineages as the largest single unexplored lever.

The hypothesis, from the state-space map rather than from a search: high market
volatility is only toxic when **cross-sectional dispersion is absent**. The map found
exactly one consistently negative joint cell — low dispersion with high volatility —
while the top dispersion tercile carries the largest per-day tail spread in the sample.

## Design: four specifications, zero new free parameters

Contract predeclared and committed before a single number was computed.

- **S0** control, the frozen unconditional overlay.
- **S1** risk-off applies only **outside** the top dispersion tercile. Reuses L021's
  0.60 threshold and L028's 2/3 boundary; re-tunes neither.
- **S2** overlay deleted entirely. Zero parameters.
- **S3** **placebo**: risk-off applies only **inside** the top tercile. Not promotable
  under any result. If the mechanism is real, S3 must lose.

Decision on annual return at the **risk-honest gross** — the largest gross whose
stationary-block-bootstrap p95 five-year drawdown stays inside 10%. All three
alternatives raise exposure, so comparing raw return would measure leverage, which is
the error [[Lineage 025 - Conviction Sizing]] made and corrected.

## Result

| spec | gross | annual | Sharpe | p95 DD | return/p95 | wf early | wf late |
|---|---|---|---|---|---|---|---|
| S0 control | 0.40 | 9.24% | 1.534 | 9.01% | 1.026 | 1.414 | 1.728 |
| S1 conditional | 0.30 | **10.25%** | 1.398 | 9.60% | **1.068** | **1.103** | 1.902 |
| S2 no overlay | — | no gross inside budget | 1.421 | ≥10.93% | — | — | — |
| S3 placebo | 0.25 | 7.58% | 1.338 | 9.87% | 0.768 | 1.338 | 1.339 |

**Verdict: `CLOSED_NO_PASS`.** S1 passed the primary metric and is not promoted, because
the contract predeclared that partial improvement is failure and its early-window
Sharpe falls 1.414 → 1.103.

## Three durable findings

**The overlay is load-bearing.** S2 settles the standing suspicion that the dispersion
gate had made it redundant return destruction. Delete it and **no** gross on the
declared ladder keeps p95 drawdown inside 10% — not even the lowest rung, at 10.93%.
That open question is closed. See [[Open Questions]].

**The mechanism is real.** S1 > S0 > S3 on both annual return and return per unit of
p95 drawdown, and the placebo is decisively worst. The direction of the conditioning
is a property of the data, not exposure luck. MISSION-07 §7's claim holds.

**My confirmatory instrument was wrong for this test, and I did not rewrite it.** The
both-windows Sharpe rule exists to catch an edge that does not transfer across time —
it retired `RANGE_POS` and closed L025. S1 does not fail that way: its early window
carries **40% more money** ($23,360 against $16,734), 2021 more than doubles, the 2023
share of PnL drops from 44.8% to **27.5%** — the best any candidate has reached on the
metric [[Lineage 022 - Maximum Breadth Momentum]] and
[[Lineage 023 - Multi Mechanism Book]] both failed to move — and $1m adverse improves
from 5.24% at 10.94% drawdown to **7.13% at 8.35%**. What falls is the ratio, because
releasing the brake in 2021 bought return with **upside** volatility, which Sharpe
penalises and a drawdown budget does not. Choosing a decision rule after seeing which
rule the candidate passes is exactly the failure predeclaration prevents, so S1 goes to
the forward record as a declared competitor and unconditioned data decides. See
[[Prospective Runtime]].

## Caveat on the primary metric

The declared gross ladder steps by 0.05, so S0 lands using 90% of the drawdown budget
and S1 96%. On return per unit of p95 drawdown, which is granularity free, the gain is
**+4.1%** and not +10.9%. The ladder was not refined after seeing this.

## Adjacent measurement: the state warmup is irreducible

The same session asked whether L026/L028 could be made live-eligible by replacing the
252-day trailing percentile with fixed TRAIN cut points. **No.** Absolute cut points
agree with the percentile rule on only **65.7%** of days and collapse the early
walk-forward window to 0.918. No shorter percentile window survives a 5% tolerance:
21d 1.335, 42d 1.154, 63d 0.980, 126d 1.087, 189d 1.387, 252d 1.532.

Mechanism: the state's autocorrelation is 0.98 at one day and 0.503 at 21, so a short
reference window differences away exactly the slow variation that carries the signal.
The 281-day warmup is intrinsic to the mechanism.

**New fragility recorded against L028:** its Sharpe ranges 0.980 to 1.532 across six
reasonable values of a percentile window nobody had ever examined. The value it
inherited happens to be the best of the six. It was inherited rather than searched, so
this is mild evidence for it — but the sensitivity is real and was not on the books.
See [[Risks]].
