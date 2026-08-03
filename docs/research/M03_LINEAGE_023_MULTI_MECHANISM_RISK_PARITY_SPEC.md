# M03 Lineage-023 — multi-mechanism risk-parity book

Date frozen before economic replay: 2026-08-02

Status: `PREDECLARED_AWAITING_DEVELOPMENT_REPLAY`

Contract: `artifacts/freezes/m03_lineage_023_multi_mechanism_development_contract.json`

## Decision, and two rejected alternatives

Independent reproduction established that Lineage-021's alpha is real, that its
edge lives in the tails (+206 bp per fortnight, positive in all five years,
+212 bp excluding 2023) and that the PnL concentration is downstream of the
signal. An exposure attribution then split that concentration in two: the binary
overlay swings deployed gross 3.15x across years, but 2023 was also the most
efficient year at 43.4% return on exposure. Holding exposure constant would move
2023's share only from 53.1% to roughly 37.8%.

**Rejected — position-level inverse-volatility sizing.** It was the obvious next
step and it is wrong. Volatility targeting moves capital toward high-volatility
periods, and the measured tail spread there is +144 bp against +305 bp when
volatility is low. It would fight the one thing the overlay gets right. Tuning
the scaling function against TRAIN to avoid that is precisely the trap that
weakened Lineage-021.

**Rejected — retuning the 60% threshold.** 2021 ran at minimum size for 98.1% of
days while earning 27.4% on exposure, which is a real cost. But the threshold has
already absorbed five TRAIN diagnostics and will not absorb another.

The binding constraint is not the distribution of the edge. It is that the edge
is **small**: 206 bp per fortnight gross, t = 1.54, netting to roughly 7% annual.
No sizing rule repairs a small edge; it only redistributes it. Combining `k`
weakly correlated mechanisms multiplies Sharpe by up to `√k`, which is the
difference between a marginal strategy and an operable one.

## The four declared mechanisms

Declared **before** any of them was measured. Each has an ex-ante economic
rationale and each is constructible from the already-verified cache
`22f8733840ec…`, which carries funding cash per unit, highs, lows and execution
volumes as well as closes. No new data is acquired.

| Id | Signal | Rationale |
| --- | --- | --- |
| `XS_MOM` | cross-sectional 7-day momentum, top-4/bottom-4 | the reproduced Lineage-021 tail bet |
| `XS_REV` | cross-sectional 1-day reversal, top-4/bottom-4 | overreaction and liquidity provision; mechanically opposed to momentum |
| `XS_CARRY` | cross-sectional trailing 7-day realised funding per unit notional | a cash flow, not a price forecast; economically distinct |
| `TS_MOM` | time-series 28-day trend, each symbol long or short against itself | directional trend premium rather than a cross-sectional one |

### Horizon discipline

Every horizon is **inherited from an existing freeze or is the canonical
minimum**; none was selected by comparison. Hold is 14 days for all four, from
Lineage-021. `XS_MOM` keeps its frozen 7-day lookback. `XS_CARRY` reuses that
same 7. `TS_MOM` reuses the 28-day window already frozen in the volatility
overlay. `XS_REV` uses 1, the shortest possible lookback, which admits no choice.

## Combination rule, fixed before observation

The candidate is the **equal-risk blend of all four declared mechanisms**. No
mechanism is dropped, reweighted or replaced on the strength of its result, and
no subset is promoted. A mechanism that loses money still receives its full risk
budget. This removes selection from the combination entirely: there is nothing
to cherry-pick.

Blending happens at the signal level, not by running four books. Each mechanism
emits a weight vector with unit absolute sum; the four are combined and the
result is executed as one netted book, so offsetting legs never pay round-trip
costs.

Risk parity is measured in two declared passes. Pass one replays each mechanism
standalone on TRAIN and records its daily PnL standard deviation. Pass two blends
with weights proportional to the inverse of those standard deviations, rescaled
so total gross equals Lineage-021's. This uses TRAIN, and says so: it is a risk
normalisation that is blind to profitability — a bad mechanism gets the same risk
budget as a good one — not a performance fit.

Universe, eligibility, gross, liquidity bounds, costs, funding, account netting,
16-slice execution, the 2% participation cap, the fail-closed gap policy and the
overlay 28d/60%/0.25 are all unchanged from Lineage-021.

## Predeclared promotion rule

Identical to Lineage-022's, so the two are directly comparable. All of:

1. All twenty Lineage-021 DEVELOPMENT floors pass.
2. Median 154-day annualised return ≥ 5% (L021: 3.47%, L022: 2.93%).
3. Negative 154-day windows < 20% (L021: 30.1%, L022: 31.4%).
4. Ex-best-year annualised return ≥ 5% (L021: 4.34%, L022: 3.70%).
5. 2026H1-gate power > 13.7% at size ≤ 2% (L021: 13.7% @ 1.2%).

Partial improvement is failure. Criteria will not be edited after observation.
Failing closes Lineage-023 and leaves Lineage-021 the standing candidate.

The pairwise correlation matrix of the four mechanisms' daily PnL is reported as
a **diagnostic**, not a criterion. If the mechanisms turn out to be strongly
correlated, `√k` was never available and that is itself the finding.

## Sealed state

B24 TRAIN only. No 2026 data acquired, opened or inferred. B24/B10 2025 consumed
and prohibited; TEST and CONFIRMATION `SEALED_UNOPENED`. Freeze `cb5fe635…`
untouched and still valid. No credential, account, order, Demo, mainnet, capital,
shadow or persistent process.
