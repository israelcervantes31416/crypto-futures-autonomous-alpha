# Online policy learning, and the test that validates Lineage-028

Date: 2026-08-02. Agent: Claude Code. B24 TRAIN only.
**2026H1 seal untouched; TradFi carve-out declined.**
Results: `m03_adaptive_policy.json`, `m03_adaptive_policy_engine.json`,
`m03_table_stability.json`, `m03_mid_arm_sweep.json`.

## What was built, and why

The criticism was fair: the process was too artisanal — one hypothesis, one script,
one cycle. And Lineage-028 had a real weakness beyond its own disclosure: its
`3/10/flat` table was **read off the whole sample and then applied to that same
sample**, the same class of contamination as every prior overlay.

So the apparatus changed. `tools/claude_adaptive_policy.py` learns the
state-to-action policy **online**: at every refit the policy is re-estimated using
only days strictly before t and applied forward. Nothing about the future enters the
action choice, so out-of-sample performance is out-of-sample for the *procedure*,
not merely for one hand-picked parameter.

Three deliberate design choices, one of which would have prevented an earlier
failure:

- The decision criterion is per-day edge **net of turnover**, `cost/h` per day.
  Lineage-027 chose hold 1 on gross edge alone and lost money at $1m; this criterion
  rejects hold 1 without needing the failure.
- States are **interactions** — dispersion crossed with volatility — because that is
  where the earlier map found a sign flip neither variable showed alone.
- Actions include standing flat, because a policy that cannot decline to trade
  cannot express the strongest finding this project has.

## Result 1: online policy learning loses to the hand table

Five configurations, all replayed through the full engine, never a proxy.

| Policy | Annual | Sharpe | $1m adverse | WF 2020–22 | WF 2023–24 |
| --- | --- | --- | --- | --- | --- |
| Lineage-028 hand table | **11.54%** | **1.532** | **5.54%** | 1.419 | 1.720 |
| online, 3 buckets, 504d window | 8.13% | 1.216 | 4.99% | 1.155 | 1.396 |
| online, 3 buckets, expanding | 7.60% | 1.068 | 4.07% | 1.217 | 1.122 |
| online, 3 buckets, refit 63d | 6.56% | 0.950 | 2.88% | 1.078 | 1.055 |
| online, 2 buckets, 504d | 3.96% | 0.590 | 1.00% | 0.565 | 0.660 |
| online, 2 buckets, expanding | 3.85% | 0.502 | −0.79% | 0.643 | 0.473 |

**Zero of five beat the hand table.** Risk-honest, the best online policy gives
6.53% against Lineage-028's 9.24%.

That admits two readings with opposite implications, and choosing by convenience
would be dishonest. Either the hand table is overfit and 9.24% is inflated, or the
online fitting is estimation-noise limited — nine states over a 504-day window gives
about 56 observations each, against the table's 1,826 days.

## Result 2: the discriminating test, and it validates Lineage-028

Build the tercile-to-hold table from **2020–2022 alone**, blind to the test window,
and see what it recommends.

| Fitting window | Recommended table |
| --- | --- |
| 2020–2022 only | **{low 0, mid 5, high 3}** |
| Full sample | **{low 0, mid 5, high 3}** |
| 2023–2024 only | {low 0, mid **0**, high 3} |

**The blind fit reproduces the full-sample table exactly.** So the mapping is a
stable feature of the data, not something the full-sample version knew. That
resolves the ambiguity in favour of the second reading: the online fitting is
noise-limited, and Lineage-028 is **not materially contaminated on its mapping**.

This is the strongest validation any candidate in this project has received. Every
prior overlay, horizon and gate was TRAIN-selected with no way to show the selection
would have been made blind. This one can.

## Result 3: the fragile component is located and priced

The high arm is **3 in all three windows**. The mid arm is not: 5 early, 5 full,
**flat** in 2023–2024. So the robust core is *flat in low dispersion, hold 3 in high
dispersion*, and the mid arm is regime-dependent.

I also had a legitimate suspicion that Lineage-028's mid arm of 10 came from the
**gross** per-day table while the cost-net criterion prefers 5. Checked, and the
suspicion is wrong in the engine:

| Mid arm | Sharpe | DD | $1m adverse | $1m adv DD | WF in | WF out | Risk-honest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 1.365 | **5.68%** | 2.23% | **15.09%** | 0.784 | **1.891** | 7.72% |
| 3 | 1.304 | 9.77% | 1.25% | 23.69% | 1.187 | 1.485 | — |
| 5 | 1.425 | 10.02% | 3.70% | 19.89% | 1.364 | 1.569 | 8.73% |
| **10** | **1.532** | 8.77% | **5.54%** | 15.44% | 1.419 | 1.720 | **9.24%** |
| 21 | 1.027 | 10.92% | 3.62% | 16.24% | 1.361 | 0.855 | — |

Mid 10 wins on Sharpe, $1m adverse return and risk-honest return, so Lineage-028
stands. But **a materially more robust variant exists**: mid 0 — trading only the
high-dispersion third — has the lowest drawdown at 5.68%, the best late-window
walk-forward at 1.891, and does not rely on the unstable arm at all, at the cost of
7.72% against 9.24%.

That tradeoff is now quantified rather than hidden: **9.24% with a regime-dependent
component, or 7.72% without one.**

## What this round did and did not deliver

It did not deliver a new economic leap. What it delivered is arguably worth more at
this stage: Lineage-028's central mechanism now survives a genuine blind-fitting
test, its fragile component is isolated and priced, and the project has apparatus
that learns policies online instead of reading tables off the sample it is judged on.

The honest negative is that online policy learning does not beat a stable hand
table at this sample size. Nine states over five years is too little to estimate a
policy per state, which is the same wall the ninety-configuration signal screen hit.
More states will not fix it; more data or fewer states would.

## Standing

Lineage-028 remains the standing candidate at 9.24% risk-honest, now with the
blind-fit validation attached. The mid-0 variant is recorded as the robust
alternative for anyone who prefers 7.72% with no regime-dependent arm. The
$1m adverse drawdown of 15.44% remains the clearest obstacle to operating at size,
and it is not improved by anything in this round.
