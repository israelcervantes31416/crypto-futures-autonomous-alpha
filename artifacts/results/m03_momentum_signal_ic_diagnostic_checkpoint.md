# Where the 018–022 family's one-year concentration actually lives

Date: 2026-08-02. Agent: Claude Code. B24 TRAIN only.
Result `c9183e04cd6b8815…`. Tool `tools/claude_momentum_ic_diagnostic.py`.
Nothing here is fitted, selected or promoted. Forward returns are used
deliberately: this scores signal quality, not a tradable rule.

## Question

Lineage-021 and Lineage-022 both earn ~53% of PnL in 2023, and breadth moved it
by one point. Before proposing any successor, is the concentration in the
**signal** or introduced downstream by the **risk and sizing layer**?

## Measurement

Per day, over the point-in-time eligible universe: Spearman IC between seven-day
causal momentum and the forward fourteen-day return, and the equal-weight
top-four-minus-bottom-four forward spread — the bet Lineage-021 actually places.
t-statistics are deflated by `sqrt(days / 14)` for the overlapping windows.

| Period | Mean IC | t | Tail spread | t | Share tail > 0 |
| --- | --- | --- | --- | --- | --- |
| 2020 | +0.0542 | 0.71 | +285.0 bp | 0.80 | 60.0% |
| 2021 | −0.0249 | −0.45 | +173.2 bp | 0.41 | 50.1% |
| 2022 | +0.0287 | 0.50 | +128.8 bp | 0.71 | 52.9% |
| 2023 | +0.0206 | 0.36 | +185.0 bp | 0.78 | 52.6% |
| 2024 | +0.0100 | 0.17 | +289.0 bp | 1.16 | 54.8% |
| **2020–2024** | +0.0152 | 0.56 | **+206.4 bp** | 1.54 | 53.7% |
| **ex-2023** | +0.0137 | 0.44 | **+212.4 bp** | 1.35 | 54.0% |
| risk-on days | +0.0476 | 1.11 | **+305.1 bp** | 1.70 | 58.7% |
| risk-off days | −0.0054 | −0.15 | +144.0 bp | 0.77 | 50.5% |

## Three findings

**The edge lives in the tails, not the cross-section.** Full-cross-section IC is
statistically indistinguishable from zero in every year and negative in 2021,
while the top-four/bottom-four spread is positive in all five. This
retrospectively explains Lineage-022 mechanically: rank-weighting every eligible
symbol diluted a tail bet with a middle that carries no information, which is
why its return fell 12.6% while its Sharpe rose. The top-k design was right.

**The signal is not concentrated in 2023.** The ex-2023 tail spread (+212.4 bp)
slightly exceeds the full sample (+206.4 bp) and clearly exceeds 2023 itself
(+185.0 bp). 2023 was not a better year for the signal. The 53% PnL
concentration is therefore introduced entirely **downstream** — by constant
notional sizing interacting with time-varying realised volatility, liquidity
bounds and which names happened to move.

**The volatility overlay is capturing real conditional structure.** The tail
spread is +305.1 bp when market volatility is below the 60% threshold against
+144.0 bp above it, and full-cross-section IC is +0.048 against −0.005. The edge
is roughly 2.1x stronger on risk-on days. Whatever the provenance of the
threshold — it was chosen after five TRAIN diagnostics and that criticism stands
— it de-gears when the edge halves rather than arbitrarily.

## Correction to the Lineage-022 checkpoint

That checkpoint concluded the family suffers "temporal regime dependence". That
is now too strong and is corrected here rather than rewritten: the **PnL** is
temporally concentrated, the **signal** is not. The distinction matters, because
signal decay would close the family while a sizing artefact is repairable
without touching the signal. The checkpoint's other conclusion stands unchanged
— cross-sectional breadth cannot fix it, and Lineage-022 remains closed.

## Honest limits

t = 1.54 over five years is **not** statistical significance. With 14-day
overlapping windows there are about 121 effective observations, and a 206 bp
gross per-fortnight spread nets down to 7.28% annual at 50% gross. This
diagnostic shows the edge is *stable across years*, not that it is *large* or
*proven*. It does not license promotion of anything, and it does not change the
measured 13.7% power of the 2026H1 gate.

## Next priority this evidence points to

Constant notional gross means constant *notional* risk, not constant *risk*.
Position-level inverse-volatility sizing — normalising each symbol's contribution
so equal risk rather than equal notional is taken — is the standard, mechanically
motivated fix and targets temporal PnL concentration directly, which breadth
provably cannot. It is distinct from the existing market-vol overlay, which
scales the whole book rather than equalising contributions within it.

Predicted ex ante, no grid, and testable on TRAIN with no holdout. Recorded as
the next candidate; not started, and not a promotion.
