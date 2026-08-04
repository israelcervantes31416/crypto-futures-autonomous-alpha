# The composition advantage is largely a SIZE effect — and two of my own claims are retracted

MISSION-08 Phase B. Two tests, run back to back. The first was designed to explain the
project's first registered durable risk. The second was designed to attack my own conclusion
from the test before it, and it succeeded.

Contract: `artifacts/freezes/m03_lineage_039_universe_size_proxy_development_contract.json`,
committed before either computed a number.
Results: `m03_lineage_039_universe_size_proxy.json`, `m08_universe_attrition_curve.json`.
TRAIN plus already-acquired post-seal data. No network, no credentials, no sealed window.

---

## Part 1 — Lineage-039: a causal size rule reproduces the frozen forty

Lineage-038 concluded that no causal rule reproduces the frozen panel, reaching "78% of control
Sharpe". It ranked by **turnover** — trailing median quote volume — plus a listing-age floor.
But Lineage-037 had already measured the thing that makes turnover the wrong axis, and recorded
it as *volume is not quality*. So L038 never tested the discriminator its own sibling had
pointed at: **size, measured independently of activity.**

Two proxies, neither ever used as a universe criterion here, both computable from the panel in
hand:

- **`TICKET`** — quote volume / trade count. Mean notional per trade. A mid cap can match a
  major's dollar volume with ten times the trades; turnover cannot see the difference.
- **`DEPTH`** — quote volume / mean |daily log return|. Inverse Amihud: dollars that change
  hands per unit of price movement. Size as resilience rather than as activity.
- **`SIZE`** — the rank average of the two, declared in advance so a composite could not be
  assembled after seeing which single proxy won.

Age 200 days is inherited from L038's own measurement and **not re-searched**, so no free
parameter is added on that axis.

### Result: at four legs the rule matches and slightly beats the frozen panel

Control is the frozen forty using the frozen membership array itself, zero funding, identical
construction. Sharpe fractions are quoted **against the control at the same leg count**:

| Best cell per proxy | Return | Sharpe | × control | Holdings inside the frozen forty |
|---|---|---|---|---|
| `LIQ_N20_legs4` (the L038 rule) | 5.04% | 0.998 | **0.892** | 0.752 |
| `TICKET_N30_legs4` | 5.63% | 1.140 | **1.019** | 0.620 |
| `DEPTH_N30_legs4` | 6.16% | 1.159 | **1.036** | 0.648 |
| **`SIZE_N30_legs4`** | **6.52%** | **1.227** | **1.097** | 0.643 |
| `SIZE_N20_legs4` | 5.60% | 1.179 | **1.054** | **0.784** |

Control at four legs: 5.57%, Sharpe 1.119. At eight legs: 6.97%, Sharpe 1.279.

**C1 (explanation) is satisfied** by `SIZE_N20_legs4`: 105% of the control's Sharpe at the same
leg count while holding 78.4% of its positions inside the frozen forty. **C2 (promotion-grade
improvement) is not** — no cell beats the control in ≥3 of 4 rolling origins on both return and
Sharpe while improving walk-forward Sharpe in both halves; the best manage 2 of 4. Partial
improvement was predeclared as failure and is treated as failure.

**My prediction was wrong in the direction that matters.** I recorded before running that the
size proxies would beat plain liquidity but would *not* clear the 95% threshold. They cleared
it. A search that found more than its author predicted was not steered.

### And L038's headline number was a leg-mismatched comparison

`LIQ_N20_legs4` reproduces L038's `age200_N20_legs4` at Sharpe **0.998 exactly**, which
validates this harness against its predecessor. But L038 divided that four-leg Sharpe by the
**eight-leg** control (1.279) to get its "78%". Like for like against the four-leg control
(1.119) it is **89.2%**. `SUPERSEDED`: the durable claim that the best causal rule reaches only
78% of control understated it by comparing across leg counts.

### The honest boundary: it explains four legs, not the operating eight

At eight legs — the configuration the runtime actually operates — every rule universe *loses* to
the frozen control, best being `DEPTH_N30_legs8` at 0.832×. And the direction reverses: on the
frozen universe more legs help (1.119 → 1.279), while on every rule universe more legs hurt
(`SIZE_N20`: 1.179 → 0.851).

That is a new finding and it is uncomfortable for Lineage-035. The +22% leg gain was tested
across three *books* by Lineage-036 but always on the *same universe*. It does not survive a
change of universe. **The leg effect looks like a property of the frozen composition rather than
a general property of the mechanism**, which concentrates the candidate's dependence on that
composition in two places instead of one: the level and the leg gain.

### What the risk becomes

Not closed, but materially reduced and now specific. The composition advantage is **largely a
size effect measurable at the time**, which is the opposite of hindsight. What remains unexplained
is the interaction between composition and leg count at the operating configuration.

---

## Part 2 — `RETRACTED`: the seven delisted names were not special

The previous artifact concluded, from a −22.6% fall in PnL per campaign, that "the seven were
disproportionately good picks and the survivors do not replace them." That conclusion had an
obvious competing explanation I had not tested: generic fragility to losing *any* seven names.

So random attrition sets were drawn and the observed loss placed inside their distribution, with
the decision rule declared **before** running so the verdict could not be chosen after seeing
where the point landed.

| Names dropped | Mean retention | p25 | p75 | Range |
|---|---|---|---|---|
| 2 | 93.0% | 85.6% | 101.2% | [78.3%, 102.6%] |
| 4 | 84.2% | 70.4% | 98.5% | [61.2%, 104.2%] |
| **7** | **67.8%** | **45.3%** | **86.5%** | **[23.5%, 95.9%]** |
| 10 | 36.3% | 15.0% | 53.2% | [−1.7%, 79.9%] |
| 14 | 2.1% | 0.0% | 0.1% | [0.0%, 16.3%] |

**The observed 77.3% sits at percentile 38 — between p25 and p75, and *above* the random mean of
67.8%.** By the predeclared rule the verdict is `PICK_QUALITY_READING_IS_WRONG_GENERIC_FRAGILITY`.
Losing those particular seven was, if anything, slightly *cheaper* than average attrition.

### The real mechanism, and it is not alpha

| | |
|---|---|
| correlation(mean eligible names/day, retention) over 40 draws | **+0.919** |
| draws with ≥16 eligible/day — what 8 legs demands | n=17, mean retention **0.898** |
| draws with <16 eligible/day | n=23, mean retention **0.323** |
| campaigns at k=7 / k=10 / k=14 | 1,228 / 533 / **30** |

Retention is almost entirely a function of **how many names remain eligible**, and eight legs per
side requires sixteen. TRAIN averaged **18.17** eligible — barely two names of margin — so
attrition looks catastrophic there. Past the floor the book simply stops trading: at fourteen
names dropped it runs 30 campaigns out of 1,558.

### Which retracts my haircut too

The restricted-universe run held **16.32** eligible names per day. The forward universe holds
**33 survivors live simultaneously**, giving **20.00** effective per day after the top-20 rule —
*more* than the full TRAIN panel's 18.17. Given r = +0.919, the restricted-TRAIN run is therefore
**not a valid estimate of forward economics**: it changes the dominant variable in a direction
the forward universe does not.

`RETRACTED`: **"forward economics sit nearer 5–6% than 7.49%."** That number came from a
configuration thinner than either TRAIN or forward. The aggregate haircut is not measurable this
way, and I should not have quoted one.

**What survives unretracted:** `FTMUSDT` really did contribute +$7,986, 24.6% of the candidate's
PnL, and it really is gone. A specific large contributor is lost. What is not supported is any
aggregate retention figure derived by striking names from a thin historical panel.

---

## What this changes operationally

**Eligible-names-per-day is the first-order driver of this candidate's economics and nobody had
measured it.** r = +0.919, with a hard mechanical floor at 2 × legs_per_side. Margin: ~2 names on
TRAIN, ~4 forward, and 13 further delistings before the top-20 cap even begins to bind.

That makes it a runtime health metric, not a research curiosity. The supervisor already guards
exposure and reconciliation; it should also record the eligible count every tick and refuse to
commit a book that is riding the floor, because a book at the floor is one delisting away from the
0.323-retention regime.

Nothing here changes which candidate operates. Nothing here licenses switching universes: C2
failed, and a rule universe measures worse at the operating leg count.
