---
id: intraday-panel-and-expectancy
type: capability
status: measured
updated: 2026-08-03
sources:
  - artifacts/freezes/m03_lineage_030_conditional_expectancy_development_contract.json
  - artifacts/freezes/m03_lineage_031_time_of_day_and_frequency_development_contract.json
  - artifacts/results/m03_lineage_030_conditional_expectancy.json
  - artifacts/results/m03_lineage_031_time_of_day_frequency.json
  - data/derived/intraday/train_15m_panel.manifest.json
  - data/derived/intraday/expectancy.report.json
---

# Intraday panel and conditional expectancy

Twenty-nine lineages searched a 40-symbol × 1827-day panel of **daily closes** until the
project's own reality check said it was exhausted: ninety causal configurations, p=0.3237,
in-sample-to-out-of-sample rank correlation −0.016. The stated remaining lever was new
data. This is that data, for the same dates.

## The panel

**1827 days × 40 symbols × 96 bars = 6.27M symbol-bars**, 2020-01-01..2024-12-31,
15-minute klines, public and checksum-verified, 89.3% coverage at 95.98 bars per live
symbol-day. Two fields the daily panel does not contain at all:

- `taker_buy_quote_volume` → **signed order flow**, never used as a predictor here
- `count` → average trade size

And 96 intraday returns a day permit realised variance, **bipower variation and therefore
jump separation**, and correlation estimated from 480 observations instead of 28.

Forbidden windows are refused in code, not remembered: 2025 (consumed) and 2026H1
(sealed, release declined). See [[Splits and Gates]].

## Lineage-030 — the model works as a model and fails as a book

Walk-forward ridge on 27 causal features, refit every 21 days on an expanding window,
penalty chosen by inner validation inside the training window only, and a strict leakage
rule: a model used from day T learns only from days t ≤ T − h.

**As a signal it beats the incumbent.** IC **+0.0291 (t=2.14)** against 14-day momentum's
+0.0178 (t=1.11). Every top feature has **sign agreement 1.00 across all 69 refits** —
this is not noise-chasing.

**As a book it loses decisively.** All five variants `NO_PASS`.

| book | @0.30 | early | late | Sharpe |
|---|---|---|---|---|
| control (L028) | 9.64% | 6.01% | **13.21%** | — |
| V0 momentum top-k | 5.63% | 1.97% | 9.23% | 1.138 |
| V1 ridge top-k | 1.79% | 4.96% | −1.33% | 0.422 |
| V2 ridge magnitude, full cross-section | 2.60% | 7.39% | −2.10% | 0.509 |
| V3 ridge magnitude, tails only | 6.80% | **10.83%** | 2.84% | 1.077 |
| V4 V3 + model's own confidence gross | 4.71% | 8.45% | 1.03% | 0.791 |

Four durable findings, each a separate answer:

**The model and momentum are temporally complementary, and that is not exploitable.** The
model has 4.6× momentum's early IC and converts it (4.96% vs 1.97%); momentum has 1.7× the
model's late IC and converts it (9.23% vs −1.33%). Blending them *after* seeing this would
be exactly the post-hoc subset selection the project already declared `NO_PROMOVIBLE` for
the XS_MOM+XS_CARRY book. Not done.

**Maximising cross-sectional IC is the wrong objective for a tail-concentrated book.** V1
has higher IC than V0 and earns a third as much. The ridge minimises squared error across
all 20 names; the book trades 8. This explains, mechanically, why a rank on one simple
statistic can beat a better-fitted model — and it is the sharpest methodological finding
of the round.

**Diluting the tails costs, again, with a completely different signal.** V2 (2.60%) against
V3 (6.80%) independently reconfirms [[Lineage 022 - Maximum Breadth Momentum]]. The edge
lives in the tails is now a robust property of this market, not an artefact of one signal.

**The model's own stated confidence is a worse exposure rule than the crude binary
overlay** (V4 4.71% against V3 6.80%), and its realised mean multiplier was 0.434 against
the control's 0.538 — so it under-levered rather than over-levered, and the loss is
allocation, not leverage. Together with [[Lineage 029 - Dispersion Conditional Overlay]]'s
S2 result, the 28d/60%/0.25 overlay has now survived both deletion and replacement by a
fitted alternative.

## The universe rule nobody had priced

Cross-validating the intraday panel against the frozen execution cache exposed that the
frozen panel is the **top 20 of the forty names by liquidity, refreshed monthly** —
exactly 7300 symbol-days a year, 20 × 365. Replacing it with "every symbol that printed a
bar" admits 35.3 names a day whose median dollar volume is **$40m against $249m**, and
costs **2.41 pp of annual return and 0.61 of Sharpe** (8.55% → 6.14%, 1.434 → 0.821).

That is larger than almost every intervention this project has tested, and it was never
documented as load-bearing. It also explains Lineage-030 mechanically: the model's
second-largest coefficient was `TURNOVER_LOG` at **−0.068 with sign agreement 1.00** — it
systematically preferred illiquid names. That is a real raw-return effect and this cost
model correctly destroys it. **The model was loading on an illiquidity premium it cannot
harvest.** See [[Capacity and Execution]].

## Lineage-031 — 00:30 UTC is not arbitrary, and frequency is refuted

Only the execution window start moves; signal, hold, state rule, overlay, gross, costs,
liquidity bound, slicing and participation cap are held exactly as Lineage-028 fixed them.
The construction reconciles against the frozen cache to **2×10⁻⁸** relative error, 100% of
cells within 1e-4, and the 00:30 window reproduces the frozen zero-funding control exactly.

| window | annual | Sharpe | early | late |
|---|---|---|---|---|
| **00:30 (incumbent)** | **8.55%** | **1.434** | 6.31% | 11.55% |
| 04:30 | 8.20% | 1.369 | 5.69% | 11.55% |
| 08:30 | 8.23% | 1.381 | 5.56% | 11.80% |
| 12:30 | 7.87% | 1.319 | 5.17% | 11.48% |
| 16:30 | 7.31% | 1.199 | 4.45% | 11.11% |

**The inherited window is the best of five**, and the decay is monotone and mechanistic:
**−0.0703 pp of annual return per hour of execution delay, R² 0.894**. Extrapolated to 24
hours that is 1.69 pp; the independently measured 2-day archive lag costs 1.03 pp. The same
alpha-decay mechanism, measured two different ways. Thirteen lineages inherited this window
without examining it and it turns out they inherited the best one.

**Frequency is refuted quantitatively.** Daily PnL correlation between windows is **0.968
to 0.995 — zero of ten pairs below the declared 0.6 threshold**. Two entry times are the
same bet placed twice: a second daily rebalance would double turnover and buy no
diversification. Higher frequency is not available from this mechanism, and the honest
answer to a request for it is that a 14-day signal held 3–10 days does not supply it. New
frequency requires a genuinely faster mechanism, and the one fast signal this panel
contains — 15-minute reversal at IC t=−30.3 — remains 4× short of its own round-trip cost.
