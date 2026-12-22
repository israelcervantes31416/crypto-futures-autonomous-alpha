---
id: forward-universe-operability
type: capability
status: active
updated: 2026-08-03
sources:
  - artifacts/results/m08_frozen_universe_forward_survival.json
  - artifacts/results/m08_delisted_name_exposure.json
  - artifacts/results/m08_universe_attrition_curve.json
  - artifacts/results/m08_forward_universe_survival_and_delisting_exposure.md
  - artifacts/results/m08_universe_composition_explained_and_a_retraction.md
---

# Forward universe operability

> **Historical page.** The research closed on 20 August 2026. No candidate, runtime or order is
> active, and the operational commands and permissions below are not current instructions. See
> [[FINAL_OVERVIEW]] for the terminal status.

Whether the hand-fixed list of forty names the bot trades **still exists**, how much economics
the missing ones carried, and the first-order risk metric this turned up. Operability, not
research: the composition science lives in [[Universe Composition]] and the running system in
[[Prospective Runtime]].

Split out of [[Universe Composition]] when the lint's narrative warning fired at 15.3 KB. It was
right — the page had grown to cover two different questions.

## The forward universe, measured — and the risk gets specific

MISSION-08 Phase B asked the operational version of the question, because the runtime starts
settling in weeks and nobody had checked whether the list it trades still exists. Detail in
[[artifacts/results/m08_forward_universe_survival_and_delisting_exposure|survival and delisting exposure]].

**Seven of the forty are gone** on post-seal data: EOSUSDT, FTMUSDT, LUNAUSDT, MKRUSDT,
SRMUSDT, WAVESUSDT and XEMUSDT. Three are not listed at all; four are listed and print no
volume.

**`CORRECTED` — the design margin does not improve forward; it *equals* the regime that
matters.** I first wrote that it improved, from TRAIN's 0.881 to a forward 0.800, on the reading
that "most of the forty had not listed yet in 2020–21". The panel says otherwise:

| year | pool printing/day | effective after the top-20 cap |
|---|---|---|
| 2020 | 22.37 | **10.87** |
| 2021 | **39.76** | **20.00** |
| 2022 | 39.00 | 20.00 |
| 2023 | 38.00 | 20.00 |
| 2024 | 37.39 | 20.00 |

Only **2020** was thin. From 2021 the pool printed 37–40 and the effective universe was
**exactly 20.00 every year**, because the cap binds. The 18.17 average is dragged by 2020 alone,
so comparing forward against it flatters forward. Post-2020 the eight-leg demand ratio was
already **16/20 = 0.800** — identical to forward.

What genuinely protects forward is the **pool**, not the effective count: 33 names printing
against a cap of 20 means 13 could delist before the cap stops binding. And L035's cliff is
better stated without reference to listing dates at all — **ten legs fails because it demands the
entire capped universe, 20 of 20**, which is the L022 whole-universe failure mode.

That correction is what motivated [[Universe Composition]]'s Lineage-040: if the cap binds every
day and 17–20 majors from the same size-selected pool are discarded daily, the cap is an
unexamined integer with forward consequence.

**`RETRACTED` — what I first concluded from the restricted re-run.** The table and mechanism
below are reported accurately, but the two conclusions I drew from them are both wrong and are
retracted in the section after next. Read them together, not separately.

Re-running the operating candidate with those seven struck from membership, so the book genuinely
re-ranks over the survivors:

| | Full forty | 33 survivors |
|---|---|---|
| Annualised at gross 0.50 | **7.49%** | 5.78% |
| Sharpe | **1.367** | 1.083 |
| p95 bootstrap DD | 8.68% | **10.08%, over budget** |
| Risk-honest point | 0.50 → **7.49%** | 0.40 → **4.65%** |

Raw retention 77.3%; **risk-honest retention 62.1%**, worse because the restricted book is more
concentrated per name, so return falls *and* drawdown rises.

**The mechanism refutes the obvious explanation.** It is not universe thinness: campaigns fall
only **1.9%** and days with enough eligible names fall 1.9%. What falls is **PnL per campaign,
−22.6%**, and price PnL, −22.1%. The book trades just as often and picks worse. **The seven were
disproportionately good picks and the survivors do not replace them.**

**The sharpest number.** `FTMUSDT` alone contributed **+$7,986, 24.6% of the candidate's entire
PnL** — and it is one of exactly **two names** where the cost model was measured against real
quoted books to **undercharge**. The single largest winner in the backtest was both
optimistically priced and is now untradeable. That is the composition risk made concrete.

**Honest bounds on this measurement**, declared in the artifact: striking names that *later*
delisted is survivorship selection applied backwards — biased upward because it holds only
survivors, downward because it discards diversification that was genuinely available and
genuinely paid. It is not a better backtest and no such claim is made.

## `RETRACTED` — both conclusions I drew from that re-run

A random-attrition curve was built specifically to attack the reading above, with the decision
rule declared before running so the verdict could not be picked afterwards. It succeeded.

**(a) "The seven were disproportionately good picks" is refuted.** Random seven-name attrition
retains a mean of **67.8%** (p25 45.3%, p75 86.5%, range 23.5–95.9%). The observed 77.3% sits at
**percentile 38** — inside the interquartile range, and *above* the random mean. Losing those
particular seven was, if anything, slightly **cheaper** than average attrition.

**(b) "Forward economics sit nearer 5–6% than 7.49%" is retracted.** The mechanism is not alpha
at all:

| | |
|---|---|
| correlation(mean eligible names/day, retention), 40 draws | **+0.919** |
| draws with ≥16 eligible/day — what 8 legs demands | n=17, retention **0.898** |
| draws with <16 eligible/day | n=23, retention **0.323** |
| campaigns at 7 / 10 / 14 names dropped | 1,228 / 533 / **30** |

Retention is almost entirely a function of **how many names stay eligible**, with a hard floor at
2 × legs_per_side. TRAIN averaged 18.17 eligible against a 16-name demand — barely two names of
margin — which is why attrition looks catastrophic there. The restricted run held **16.32**
eligible/day; the forward universe holds **20.00**, *more* than the full TRAIN panel. Given
r = +0.919 the restricted run is therefore **not a valid estimate of forward economics**, and I
should not have quoted one.

**What survives unretracted:** `FTMUSDT` really contributed +$7,986, 24.6% of the candidate's PnL,
and it really is gone. A specific large contributor is lost. No aggregate haircut follows from it.

**What this promotes to a first-order risk metric:** eligible-names-per-day, which nobody had
measured. The runtime now records the headroom to the floor on every intent and in every `HEALTH`
entry, because a book riding the floor is one delisting away from the 0.323 regime.
Detail in [[artifacts/results/m08_universe_composition_explained_and_a_retraction|composition explained and a retraction]].

### Two measured findings that cut the other way

**Continuity is strong.** The forward book is not drawn from names that were in the list but
rarely eligible in it: of 1,827 TRAIN days, the forward top-20 carries a mean **1,258 days of
TRAIN membership (69%)** against **358** for the 13 survivors below the cut, and exactly one
member — `ZECUSDT`, 244 days — has thin history. The forward book trades what the backtest traded.

**The cost-model optimism leaves with the delistings.** The two names the microstructure
validation measured as **undercharged** by the flat spread model are `FTMUSDT` and `TRBUSDT`.
FTMUSDT is absent post-seal; TRBUSDT survives but ranks 26th, below the top-20 cut. **Neither
enters the forward book.** That does not recover the lost PnL — it means the mispriced part of it
was never collectible. The delisting haircut and the cost-model optimism land on the *same names*,
which is why they partially offset rather than stack.

**The instrument that settles it already exists.** [[Prospective Runtime]] uses the frozen
forty. If the advantage is real it persists forward; if it was an artifact of composition or
selection, forward performance will disappoint. That needs no new work, only time.
