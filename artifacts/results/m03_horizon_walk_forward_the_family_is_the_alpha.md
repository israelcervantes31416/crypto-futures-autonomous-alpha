# The family is the alpha; the configuration barely matters

Date: 2026-08-02. Agent: Claude Code. B24 TRAIN only. No 2026 data acquired,
opened or inferred. Freeze `cb5fe635…` untouched. No Demo call, no persistent
process, no capital.

## Why this test

The signal screen had zero walk-forward skill — rank correlation −0.016, blind
pick losing money. The horizon map is a different procedure and it produced
Lineage-024, so it earned the same scrutiny rather than the benefit of the doubt.
Twenty (lookback, hold) pairs replayed through the **full engine**, not the proxy,
because the proxy misranks across holds and hold is the axis under test.

Split declared before reading: select on 2020-01-01 through 2022-12-31, judge on
2023 onward. Then reversed, to separate genuine transfer from a favourable second
window.

## The horizon search does generalise, unlike the signal screen

| | Signal screen | **Horizon search** |
| --- | --- | --- |
| In-sample / out-of-sample Sharpe correlation | −0.016 | **+0.454** |
| Configurations positive out-of-sample | 45/90 (50%) | **19/20 (95%)** |
| Blind pick out-of-sample | −0.252, loses money | **+1.293, +13.28% annual** |

## But the ranking inside it has almost no skill

| Direction | Top five | Remaining fifteen | Gap |
| --- | --- | --- | --- |
| Select 2020–22, judge 2023–24 | +1.174 | +1.118 | **+0.056** |
| Select 2023–24, judge 2020–22 | +0.744 | +0.705 | **+0.039** |

Picking the best horizon buys about four hundredths of a Sharpe point in either
direction. That is noise.

## What is robust is the family itself

| Window | Mean Sharpe | Positive |
| --- | --- | --- |
| 2020–2022 | +0.715 | **20 of 20** |
| 2023–2024 | +1.132 | **19 of 20** |

Every horizon configuration of cross-sectional momentum is positive in the first
window and all but one in the second. This is the strongest evidence this project
has produced for its core mechanism, and it did not come from a twenty-fifth
lineage — it came from testing the twenty configurations already built.

The later window is richer by +0.417 Sharpe, so absolute out-of-sample figures are
flattered by the period. That confound affects the levels, not the cross-
configuration comparison, since every configuration sees the same market.

## What this does to Lineage-024

| | 2020–2022 | 2023–2024 | Out-of-sample annual |
| --- | --- | --- | --- |
| Lineage-021 (7, 14) | +0.763 | **+1.538** | 11.97% |
| Lineage-024 (14, 5) | **+0.883** | +1.504 | **15.27%** |

Each wins one window on Sharpe and they average to 1.151 and 1.194 — effectively
tied. Lineage-024's return advantage does survive (15.27% against 11.97%), but its
Sharpe advantage does not.

So the honest revision: **Lineage-024 is a modestly better configuration of the
same robust family, not a materially better strategy.** The in-sample gap of 9.79%
against 7.28% overstated it, exactly as a horizon chosen on the full sample would.

## The synthesis that matters

Cross-sectional momentum on this universe is real and robust across horizons and
across both halves of the sample. Almost everything layered on top of it has not
survived contact with an honest test:

- breadth diluted the tails (Lineage-022, closed);
- a carry sleeve added a funding coupon and lowered price alpha (Lineage-023, closed);
- eighteen alternative signal families screened to nothing (withdrawn);
- the horizon choice buys ~0.04 Sharpe, which is noise;
- the drawdown floor was being cleared by a lucky path, and honest sizing puts the
  return near 6% rather than 9.8%.

Twenty-four lineages of configuration search have been optimising noise on top of
a modest but genuine mechanism. The mechanism is worth roughly 6% annual at a
genuinely controlled 10% drawdown budget, and no amount of further configuration
work on this panel is going to change that number.

## Consequence for what to do next

Configuration search on this panel is finished — not because searching is
forbidden, but because it has been measured and it buys ~0.04 Sharpe. The
remaining levers that could change the economics are, in order of expected value:

1. **Genuinely new data.** Bid/ask, trades and depth would make the 15-minute
   reversal (IC t = −30.3, gross 1.92 bp against 16 bp taker) testable under
   passive execution, which is the only measured signal in this project with
   overwhelming statistical strength.
2. **Forward collection.** Now authorised under MISSION-06 §7, and the only source
   of data with no selection conditioning at all.
3. **More venues or symbols**, which raises breadth in a way cross-sectional
   reweighting of the same forty names cannot.

Nothing here changes the standing candidate. Lineage-024 remains, now correctly
described as a modest configuration improvement rather than a 34% one.
