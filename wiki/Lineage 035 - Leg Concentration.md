---
id: lineage-035-leg-concentration
type: lineage
status: development-pass-live-eligible-standing-candidate
updated: 2026-08-03
sources:
  - artifacts/freezes/m03_lineage_035_leg_concentration_development_contract.json
  - artifacts/results/m03_lineage_035_leg_concentration.json
  - artifacts/results/m03_lineage_035_verified.json
  - artifacts/results/m03_lineage_035_turning_point.json
  - artifacts/results/m03_lineage_034_short_warmup_gate.json
---

# Lineage 035 — leg concentration

[[Lineage 024 - Horizon Ridge]] with **one integer changed**: `legs_per_side` 4 → 8, plus
the risk-honest gross that change affords, 0.30 → 0.50. Nothing else moves.

## Why the bar was L024 and not L028

[[Lineage 028 - State Dependent Hold]] reaches 9.24% but needs 281 days of post-seal
history and cannot operate until roughly 2027-04. Comparing a live-eligible candidate
against something unavailable would be meaningless. L024 at 6.13% is the incumbent that can
actually run, so it is the bar.

## Result

| | L035 | L024 incumbent |
|---|---|---|
| risk-honest gross | 0.50 | 0.30 |
| annualised return | **7.49%** | 6.13% |
| Sharpe | **1.367** | 1.222 |
| bootstrap p95 drawdown | **8.64%** | 8.89% |
| $1m baseline / adverse | 5.65% / 4.34% | — |
| walk-forward Sharpe | **1.231 / 1.544** | 0.945 / 1.516 |
| floors | 20/20 | 20/20 |
| warmup | 49 days | 49 days |

**+22.1% of return at LOWER risk** — the p95 drawdown falls, so the gain is not bought with
concentration risk. And the warmup is identical, so this is a strict upgrade with no delay
cost. First operable day approximately **2026-08-21**.

## What makes it credible

It beats the incumbent in **4 of 4 rolling origins** on **three readings**: annualised
return, Sharpe, and return per unit of realised drawdown. The last two are **scale-free** and
therefore cannot be manufactured by the gross correction described below. Walk-forward Sharpe
improves in **both** halves — the standard that retired `RANGE_POS`, closed
[[Lineage 025 - Conviction Sizing]] and validated [[Lineage 026 - Idiosyncratic Gate]].

**My directional prediction was wrong, and that is the strongest evidence this was not
steered.** I declared before running that *fewer* legs would win, because
[[Lineage 022 - Maximum Breadth Momentum]] lost 12.6% diluting tails and Lineage-030's V2
lost the same way. The measurement is the opposite, and monotone: 3 legs 5.39%, 4 legs
6.13%, 5 legs 6.32%, 6 legs 6.65%, **8 legs 7.49%**.

## The turning point, and why eight

- **9 legs** returns more (7.92%) but at Sharpe 1.281, p95 drawdown **9.89%** — 99% of the
  budget — and worse $1m adverse (4.01% vs 4.34%).
- **10 legs fails floors.** The point-in-time universe averages **18.17** live symbols, so
  top-ten-and-bottom-ten demands essentially the whole universe and campaigns fall to 1479,
  below the frozen floor of 1500. The limit is mechanical: universe size.

Eight is the point with headroom, and 8–9 is a plateau rather than a knife edge.

## A durable claim this corrects

PROJECT_STATE recorded that *the edge lives in the tails* and that breadth dilutes a tail
bet. That is true about the **weighting scheme**, not about the **count**. Lineage-022 used
rank-demeaned weights across the whole universe, putting mass on middle names carrying no
information. This candidate equal-weights the *extremes* of an 18–20 name universe and still
excludes the middle. Taking **more** tail names at equal weight is better; putting weight on
the middle is worse. **Four was never special** — it was inherited from
Lineage-018 without examination.

And the old claim is not refuted: 10 legs demands the full universe and fails, which is
exactly Lineage-022 reappearing at the mechanical limit. Both hold once count and weighting
are separated.

## A method error found and corrected mid-run

The first pass compared every leg count at a **fixed** gross of 0.30 and found none robust.
That is the wrong test for a hypothesis whose mechanism is that higher Sharpe affords more
gross — fixing gross removes the mechanism under test. It is the
[[Lineage 029 - Dispersion Conditional Overlay|Lineage-029]] error in a different costume.
The corrected comparison at each configuration's own risk-honest gross is the one reported,
the scale-free checks are reported precisely because the correction cannot touch them, and
both passes are in the record.

## Lineage 034, the failure that preceded it

Before this, binary regime gates with absolute thresholds and ≤28-day lookbacks were tested
as a route to a short-warmup candidate: dispersion level, cross-sectional dispersion,
breadth, and volatility expansion, at two threshold quantiles each. **None was robust** —
best 3 of 4 origins — and **every gate was worse than no gate at all** on the full sample
(best 5.90% against ~6.13%).

That is the **fourth** independent confirmation that the dispersion state's value lives in
its **percentile** representation, which intrinsically costs 281 days: absolute cut points,
shorter windows, hybrid reference distributions, and now absolute binary gates have all
failed. L035 sidesteps the problem by not using the state at all.

## Honest limits

- **It does not beat L028** (7.49% vs 9.24%). L028 remains the better book and the
  provisional benchmark; it simply cannot be operated for eight months. L035 is the best
  book that *can* be.
- **Still TRAIN-informed.** The leg count was chosen on TRAIN behaviour like every other
  parameter here. Rolling-origin plus both-halves verification is the strongest available
  standard, not a clean out-of-sample result.
- **One origin dominates the levels.** The 2023-01 origin returns 14–18% while the other
  three return 0.5–4.7%. The *ranking* is consistent across all four, which is what the
  robustness test measures, but the absolute levels lean on one favourable year.
- **No prospective evidence yet.** [[Prospective Runtime]] is the instrument, from ~2026-08-21.
