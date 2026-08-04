# Lineage-024 — horizon ridge, 20/20 PASS and the new standing candidate

Date: 2026-08-02. Agent: Claude Code. B24 TRAIN only. No 2026 data acquired,
opened or inferred. Freeze `cb5fe635…` untouched.
Contract `0ba606fd37cfa2c89ff8c1e921e14f313cbf25afecee0c714f2bf957ad838e09`,
predeclared and committed before the falsification suite ran.
Results `88c8b841…`, `113e4db8…`, `2681bf57…`, `95a494ff…`, `d0caa8f6…`, `40bee61a…`.

## Two of my own conclusions withdrawn

**"Further search has negative expected value" — withdrawn.** It treated 23
correlated lineages as 23 independent tries. A White reality check with a
stationary bootstrap over a 144-cell horizon grid measures the effective number
of independent tries at **34.4, not 144**: correlation absorbs three quarters of
a search. The same overstatement inflated the K=23 penalty applied to
Lineage-021. The claim was too absolute and this session refutes it empirically —
one pass produced a materially better candidate.

**"The panel is exhausted" — withdrawn.** `execution_open` and
`execution_quote_volume` carry sixteen 15-minute bars per symbol per day, roughly
half a million price observations, and twenty-three lineages had used them only
to fill orders, never to predict.

## What the intraday survey found, and why it is not the answer

15-minute cross-sectional dislocations revert with **IC t = −30.3** over 23,884
bars — twenty times the statistical strength of anything else in this project,
and not bid-ask bounce, since it survives to lag 2 (t = −11.3) and lag 3
(t = −7.2). It is also economically dead: the gross tail spread is **1.92 bp
against 16 bp of taker round-trip cost**, short by a factor of eight.

Harvesting it would require passive maker fills, and this panel has no bid/ask,
no trades and no intra-bar high/low. Modelling fill probability from what is here
would be fabricating the most important assumption, so it is not attempted.

## The horizon map, and the corner the project was stuck in

That failure prompted mapping something nobody had drawn: gross edge, cost and
net annualised return across a lookback × hold grid, on the causal 00:30 grid
where the system trades, with the signal ending **one day before** the fill so
the 1.9 bp reversal cannot leak in.

Short-lookback cells collapsed under that causal gap exactly as bounce should
(L=1,H=1 went from −4.9% to −51.0%). The ridge did not move. It sits at
**lookback 14–28 with holds 1–10** and dominates the **lookback 7, hold 14**
corner where all twenty-three lineages sat.

The economics are coherent rather than lucky. Lineage-021 pairs a **noisy 7-day
signal** with a **long 14-day hold** — the worst of both. A 14-day signal is far
more stable, so consecutive rankings overlap and account netting cancels most of
the nominal turnover of a fast rebalance. That prediction held: hold went 14 → 5,
nominal turnover 2.8×, realised turnover only **1.6×** ($6.2m → $10.2m).

## Lineage-024: 20/20 floors

| | Lineage-021 | **Lineage-024** |
| --- | --- | --- |
| Lookback / hold | 7 / 14 | **14 / 5** |
| Baseline PnL | $33,995.92 | **$45,711.00** |
| Annualised | 7.28% | **9.79%** |
| Daily Sharpe | 1.153 | **1.189** |
| Max drawdown | 8.37% | **7.08%** |
| First half | $7,574 | **$12,261** |
| Adverse | 6.73% | **8.75%** |
| Leave-best-year | $15,936 | **$21,027** |
| Leave-best-symbol | $26,939 | **$35,697** |
| Zero-funding retention | 87.7% | **90.4%** |
| Exact inversion | −$40,705 | **−$56,864** |
| $1m baseline | 6.03% | **6.68%** |
| Median 154-day window | 3.47% | **5.07%** |
| Ex-best-year annualised | 4.34% | **5.73%** |

Everything else — universe, legs, gross, overlay 28d/60%/0.25, costs, funding,
liquidity bounds, netting, 16-slice execution, participation cap, gap policy — is
byte-identical to Lineage-021. Only two integers changed.

**Lineage-024 is the first candidate in this project whose median five-month
window and ex-best-year return both clear the 5% promotion bar.** Both were
central failures of Lineage-021 and neither was fixable by breadth (022) or by
mechanism diversification (023).

## The honest costs

- **At $1m under adverse costs it is worse**: 4.84% against 5.13%, and drawdown
  10.21% against 5.80%. Higher turnover means impact bites harder at scale. The
  frozen drawdown floor applies to the $100k baseline, where 7.08% passes, but
  this degradation is real and is not hidden behind that reading.
- Minimum margin buffer 34.1× against 37.8×, both far above the 10× floor.
- 2023 still carries 54.0% of PnL, essentially unchanged from 53.1%. The
  concentration was never a horizon problem.
- **Gate power is unchanged**: 13.6% against 13.7%, with the null size rising to
  7.4%. A 34% better strategy does not make the 2026H1 gate more informative,
  because the binding floors are short-window sign tests that a higher annual
  return does not help. That is evidence about the instrument, not the candidate.

## Status and governance

Honest epistemic status: **TRAIN-selected**, exactly like the Lineage-021 overlay,
which was itself chosen after five TRAIN diagnostics. Reality-check p for the
searched grid is **0.187**, against 0.006 unadjusted. This is a better candidate
at the same epistemic standing, not a validated one.

Freeze `cb5fe635…` names Lineage-021's parameters. It is **not** redirected to
Lineage-024 and has not been touched. Pointing a sealed holdout at a different
candidate would be changing the candidate mid-freeze; a Lineage-024 selection
freeze would be a separate artefact requiring its own human authorization.

## Next

The overlay 28d/60%/0.25 was tuned for lookback 7 / hold 14 and inherited here
unexamined. At this configuration it costs 6.3 points of annual return
(16.07% → 9.79%) to cut drawdown from 23.35% to 7.08%. It is plausibly
mis-specified for a faster book, and that is the largest single unexplored lever
on the new candidate — but re-deriving it on TRAIN is the same trap that weakened
Lineage-021, so it needs a predeclared, performance-blind rule rather than a grid.
