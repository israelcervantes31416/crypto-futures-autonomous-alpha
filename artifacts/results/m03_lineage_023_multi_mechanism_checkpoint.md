# Lineage-023 — multi-mechanism equal-risk book, closed NO_PASS

Date: 2026-08-02. Agent: Claude Code.
Contract `286cd1191df8d55505abfd0f0e9d5aa763a048847c6f6c7e2335428ecd6fa1b0`,
predeclared and committed before any Lineage-023 number was computed.
B24 TRAIN only. No 2026 data acquired, opened or inferred. Freeze `cb5fe635…`
untouched. Results `2efd9521…`, `7b50ab02…`, `fd1d3acd…`, `f6715c75…`.

## Verdict: NO_PASS on criterion 1

The predeclared equal-risk blend earns **1.50% annualised at Sharpe 0.459 and
PF 1.082**, failing the 5% return, 0.80 Sharpe and 1.20 profit-factor floors
outright. It never reached criteria 2–5. Lineage-023 closes; Lineage-021 remains
the standing candidate.

## Standalone mechanisms

| Mechanism | PnL | Annualised | Sharpe | DD |
| --- | --- | --- | --- | --- |
| `XS_MOM` | +$33,965 | 7.27% | 1.150 | 8.37% |
| `XS_REV` | **−$23,028** | −4.93% | −1.909 | 23.11% |
| `XS_CARRY` | +$21,865 | 4.68% | 0.685 | 12.38% |
| `TS_MOM` | +$37,484 | 8.03% | 0.574 | 23.61% |

One-day cross-sectional reversal is strongly negative after costs. The ex-ante
rationale — overreaction and liquidity provision — was wrong at this horizon in
perpetual futures; the data says one-day continuation, consistent with momentum.

## The specification error, which is mine

The predeclared rule forbade dropping or reweighting any mechanism after
observation, and it bound: `XS_REV` stayed in at full budget. That part worked as
intended and prevented cherry-picking.

The flaw is elsewhere. Inverse-volatility risk parity allocates by volatility,
not by conviction. `XS_REV` has the **lowest** daily standard deviation of the
four ($135 against $331, $358 and $732), so the rule handed it **α = 0.507** —
over half the risk budget to the only losing mechanism. With no expected-return
input, inverse-vol weighting is guaranteed to overweight whichever leg happens to
be quietest, regardless of merit. That was visible when the contract was written
and I did not catch it. It is a specification error, not a data surprise.

## Durable finding: the diversification was real

The predeclared diagnostic — pairwise correlation of daily PnL — is the part of
this lineage that survives.

| | XS_MOM | XS_REV | XS_CARRY | TS_MOM |
| --- | --- | --- | --- | --- |
| **XS_MOM** | 1.000 | −0.687 | **0.104** | 0.351 |
| **XS_REV** | −0.687 | 1.000 | −0.127 | −0.238 |
| **XS_CARRY** | 0.104 | −0.127 | 1.000 | **0.004** |
| **TS_MOM** | 0.351 | −0.238 | 0.004 | 1.000 |

`XS_CARRY` is **genuinely orthogonal** to both price-momentum mechanisms (+0.104
and +0.004). The `√k` gain the lineage was built on was available. The blend
failed on allocation, not on the diversification premise.

## Post-hoc diagnostic — NOT PROMOTABLE

Recorded so the obvious follow-up question is answered once, correctly labelled.
**This subset was chosen after seeing standalone results. Its DEVELOPMENT numbers
are TRAIN-selected and cannot support promotion under any circumstances.**

An equal-notional `XS_MOM` + `XS_CARRY` book returns 7.16% at Sharpe 1.218 with
**drawdown 5.04% against Lineage-021's 8.37%**, and $1m replays of 7.24% and
5.99% against 6.03% and 5.13% — capacity decay essentially disappears. Median
154-day return rises to 5.15%, negative windows fall to 19.3%, ex-best-year rises
to 5.46% and 2023's share falls from 53.1% to **40.1%**. It clears all twenty
Lineage-021 floors and all five Lineage-022 criteria.

## Why that attractive result still does not change the 2026H1 recommendation

Measured against the actual frozen gate it is **worse**, not better:

| | L021 | post-hoc MOM+CARRY |
| --- | --- | --- |
| `maximum_positive_symbol_share` | 16.5% | **8.2%** |
| `zero_funding_retention_minimum` | 64.7% | **45.3%** |
| **Joint gate power** | **13.7%** | **6.0%** |
| Size on zero-alpha null | 1.2% | 0.0% |

Zero-funding retention is 71.47% over the full sample — barely above the 70%
floor — and fails in more than half of 154-day windows. A material share of the
combination's apparent alpha is **funding income, not price alpha**, which is a
different risk: it is exposed to funding-regime shifts and to exchange policy,
not just to price prediction. Concentration also worsens, because the carry
sleeve piles into whichever perp carries extreme funding.

The meta-finding matters more than the candidate. My own five predeclared
criteria — median window, negative fraction, ex-best-year — would have promoted
this book. **The frozen twenty-floor gate caught the funding dependence and the
concentration that my simpler criteria missed.** That is direct evidence that
freeze `cb5fe635…` is a better-designed decision rule than the re-specification I
proposed and rejected earlier, and it further vindicates refusing to relax it.

## Decomposition: the carry sleeve adds a coupon, not price alpha

Result `6d2c1418…`. Separating funding income from price PnL settles what the
combination is actually buying.

| Book | Total | Funding | Funding share | Ex-funding residual |
| --- | --- | --- | --- | --- |
| `XS_CARRY` standalone | $21,865 | $11,666 | **53.4%** | 2.18%, Sharpe 0.321 |
| `XS_MOM`+`XS_CARRY` | $33,448 | $9,544 | 28.5% | **5.12%, Sharpe 0.879** |
| Lineage-021 alone | $33,996 | $4,179 | 12.3% | **6.38%, Sharpe 1.023** |

Adding the carry sleeve **lowers** pure price alpha from 6.38% to 5.12% and
Sharpe from 1.023 to 0.879. The drawdown and capacity improvements are not extra
alpha; they come from replacing part of the price bet with a funding coupon that
smooths the equity curve. Half the carry sleeve's own return is the coupon
itself, and its ex-funding residual is weak at Sharpe 0.321.

Funding carry is a real premium, not a fake one. But it is a **different
business** with different risks — exchange funding policy, regime compression and
crowding — and this project already closed Lineage-005, 006 and 007 on carry for
defensible reasons. The frozen `zero_funding_retention_minimum` floor exists
precisely to stop a candidate being carried by the coupon, and at 71.47% this
book barely clears it.

This closes the Lineage-024 sketch below on its own terms: a performance-blind
combination rule would inherit exactly this dilution.

## Opinion and next priority

Three lineages have now been predeclared and closed honestly against
Lineage-021, and each taught something durable: breadth dilutes a tail bet
(022), an orthogonal carry sleeve genuinely diversifies price momentum (023),
and short-window gates punish funding dependence more than they reward
consistency (023).

A clean successor is defensible but must be honest about contamination. It would
predeclare a **performance-blind** combination rule — for example, combine
`XS_MOM` with whichever declared mechanism has the lowest absolute correlation to
it, allocating by conviction-neutral equal notional rather than inverse
volatility — and would have to accept that formulating that rule after seeing
these results leaves it TRAIN-informed. Its DEVELOPMENT numbers would be
suggestive, never validating.

Recommendation on 2026H1 is unchanged and, if anything, firmer: **do not spend
it yet**. Nothing measured here raises gate power above 13.7%, and the most
attractive-looking book lowers it to 6.0%.
