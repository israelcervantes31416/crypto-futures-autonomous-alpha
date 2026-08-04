# The universe the bot is about to trade: survival, and what the missing names were worth

> ## `CORRECTIONS` — read before the body
>
> This artifact is left as written and corrected here rather than rewritten, because it is
> evidence. Three of its claims did not survive later measurement:
>
> 1. **"The design margin got *better* forward" (§1) is wrong.** It compared forward against
>    the all-TRAIN average of 18.17 effective names. That average is dragged by 2020 alone: the
>    pool printed 22.37 names/day in 2020 but **39.76 in 2021** and 37–40 after, and the
>    effective count was **exactly 20.00 every year from 2021** because the top-20 cap binds. So
>    the post-2020 demand ratio was already 0.800 — **identical** to forward, not worse. The
>    margin is *equal*, not better. What genuinely protects forward is the pool: 33 printing
>    against a cap of 20 allows 13 delistings before the cap stops binding.
> 2. **"The seven were disproportionately good picks" (§3) is refuted.** A random-attrition
>    curve places the observed loss at **percentile 38** of matched random seven-name draws,
>    *above* the random mean of 67.8%.
> 3. **"Forward economics sit nearer 5–6% than 7.49%" (§6) is retracted.** Retention correlates
>    **r = +0.919** with eligible names per day and the restricted run held 16.32 while forward
>    holds 20.00, so it was never a valid forward estimate.
>
> The measurements in §1–§5 are reported accurately; the inferences named above are not.
> Full accounting in `m08_universe_composition_explained_and_a_retraction.md`.

MISSION-08 Phase B. Two measurements, run because the operating candidate starts settling
forward in weeks and nobody had checked whether the hand-fixed list it trades still exists.

Tools: `tools/claude_frozen_universe_forward_survival.py`,
`tools/claude_delisted_name_exposure.py`.
Results: `m08_frozen_universe_forward_survival.json`, `m08_delisted_name_exposure.json`.
Post-seal data already on disk plus TRAIN. No network, no credentials, no sealed window.

## 1. Seven of the forty are gone, and the design margin got *better*

On the post-seal forward panel, July 2026:

| | |
|---|---|
| Frozen list | 40 names |
| Still listed and printing volume | **33** |
| Absent | **7** — EOSUSDT, FTMUSDT, LUNAUSDT, MKRUSDT, SRMUSDT, WAVESUSDT, XEMUSDT |

`EOSUSDT`, `LUNAUSDT` and `SRMUSDT` are not listed at all; `FTMUSDT`, `MKRUSDT`, `WAVESUSDT`
and `XEMUSDT` are listed but printed no volume.

The operability question was whether eight legs per side still has room. Lineage-035 located
that cliff precisely: ten legs **fails its floors** because the point-in-time universe averages
18.17 live names on TRAIN, so top-10/bottom-10 demands essentially everything. The answer is
reassuring, and for a reason worth naming:

| | TRAIN | Forward |
|---|---|---|
| Live frozen names per day | 18.17 (average) | **33.00 (constant)** |
| Effective universe after top-20 | below 20 much of the time | **20.00** |
| Names demanded by 8 legs/side | 16 | 16 |
| **Demand ratio** | 0.881 | **0.800** |

TRAIN's universe was thin because most of those names had not listed yet in 2020–2021. Forward,
all 33 survivors are live simultaneously, so the top-20 rule is saturated every day and the leg
demand ratio *improves*. **The eight-leg choice is more robust forward than it was in sample**,
and raising it is still not licensed: nine legs would demand 18 of 20 and ten would demand the
entire universe, which is the Lineage-022 failure region.

## 2. What the missing names were worth: between 24% and 38%

The operating candidate exactly as declared — legs 8, gross 0.50, lookback 14, hold 5:

| | Full frozen forty | Restricted to the 33 survivors |
|---|---|---|
| Annualised, gross 0.50 | **7.49%** | **5.78%** |
| Sharpe | **1.367** | **1.083** |
| p95 bootstrap drawdown | 8.68% | **10.08% — over the 10% budget** |
| Total PnL | $32,442 | $24,594 |
| Risk-honest operating point | gross 0.50 → **7.49%** | gross 0.40 → **4.65%** |

- **Raw retention at the same gross: 77.3%.**
- **Risk-honest retention: 62.1%** — 4.65% against 7.49%. The gap is larger than the raw one
  because the restricted book is *more* concentrated per name, so drawdown rises while return
  falls and the honest gross has to come down a rung.

Rolling origins at the same gross: 2021-07 retention **−10.8%** (2.25% → −0.24%), 2022-01
**130.4%**, 2022-07 37.5%, 2023-01 80.3%. Not uniform, and one origin flips sign.

### Naive attribution says 12.3%, and it is misleading in both directions

| Symbol | PnL contribution |
|---|---|
| FTMUSDT | **+$7,986** |
| LUNAUSDT | +$1,152 |
| SRMUSDT | +$481 |
| MKRUSDT | +$329 |
| XEMUSDT | $0 |
| WAVESUSDT | −$2,732 |
| EOSUSDT | −$3,239 |
| **Net** | **+$3,978 = 12.3% of total** |

Net 12.3% understates it, because two of the seven lost money and netting a winner against
losers is not the counterfactual. **FTMUSDT alone is +$7,986 = 24.6% of the candidate's entire
PnL.** And the re-ranked restricted run loses 24% of raw PnL and 38% of risk-honest return,
which is more than any single-name attribution shows.

## 3. The mechanism, and it refutes my own first hypothesis

My first reading was that the loss is mechanical: fewer names means a thinner universe, which
collides with the 16-name leg demand and kills campaigns. **The decomposition refutes it.**

| | Full | Restricted | Change |
|---|---|---|---|
| Campaigns | 1,558 | 1,528 | **−1.9%** |
| Days with ≥16 eligible | 1,583 | 1,553 | **−1.9%** |
| Mean eligible names/day | 18.17 | 16.32 | −10.2% |
| Gross traded notional | $7.22M | $6.80M | −5.7% |
| **Price PnL** | **$36,613** | **$28,517** | **−22.1%** |
| Cost PnL | $6,373 | $6,027 | −5.4% |
| **PnL per campaign** | **20.8** | **16.1** | **−22.6%** |

The book trades essentially as often; it earns 22.6% less per campaign. **This is not a breadth
artifact — it is pick quality.** The seven removed names were disproportionately good picks, and
the surviving 33 do not replace them.

## 4. What this does and does not mean

**It does not change which candidate operates.** Nothing better is live-eligible, and a
restricted-universe backtest is not a candidate: striking names that *later* delisted is
survivorship selection applied backwards, biased upward because it holds only survivors and
downward because it discards diversification that was genuinely available and genuinely paid.
Neither direction is dismissible and both are declared in the artifact.

**It does change the honest forward expectation, and it sharpens the open composition risk into
something specific.** The single largest contributor to the reported economics — FTMUSDT, 24.6%
of total PnL — is also one of exactly **two names where the cost model was measured against real
quoted books to *undercharge*.** So the biggest winner in the backtest was both optimistically
priced and is now untradeable. That is a concrete instance of the universe-composition risk, not
an abstract worry.

And it cuts against a comfortable reading of the LUNAUSDT counter-evidence. Yes, the panel held
losers to zero, which is real evidence against performance cherry-picking. But the *winners* it
held include instruments that no longer exist, and no measurement on TRAIN can say whether the
names that replaced them carry the same edge. **The forward record decides, and it starts in
weeks.**

## 5. Two things that cut the other way, and both are measured

**Continuity is strong.** A worry worth checking: the forward book could be drawn from names
that were *in* the frozen list but rarely eligible in it, in which case the backtest would say
little about them. It is not. Of 1,827 TRAIN days, the forward top-20 by liquidity carries a
mean **1,258 days of TRAIN membership (69%)**, against **358 days** for the 13 survivors below
the cut. Exactly **one** of the twenty has thin history — `ZECUSDT`, 244 days. The forward book
trades the names the backtest actually traded.

**The cost-model optimism leaves with them.** The microstructure validation against real quoted
books found the flat spread charge undercharges in exactly two names, and flagged that both had
been large PnL contributors. Forward:

| Name | Forward status |
|---|---|
| FTMUSDT | **absent post-seal, not traded** |
| TRBUSDT | **surviving but rank 26, below the top-20 cut, not traded** |

So the two names where reported economics were measurably *optimistic* are both out of the
forward book. That does not recover the lost PnL — it means the part of it that was mispriced
was never collectible anyway. The delisting haircut and the cost-model optimism are **the same
names**, which is why they partially offset instead of stacking.

## 6. What follows

Do not restrict the universe and do not raise the leg count. Both would be fitting to a
property of the live window. What is warranted is a haircut on expectation, stated rather than
implied: if the forward panel's replacement names behave like the survivors rather than like the
departed, the candidate's forward economics sit closer to **5–6%** than to 7.49% — and the
runtime will measure which, without any further backtesting.
