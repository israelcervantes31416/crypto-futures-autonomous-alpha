---
id: universe-composition
type: mechanism
status: open-question-with-material-risk
updated: 2026-08-03
sources:
  - artifacts/results/m03_lineage_036_legs_generality.json
  - artifacts/results/m03_lineage_037_universe_scaling.json
  - artifacts/results/m03_lineage_038_universe_by_rule.json
  - artifacts/results/m03_lineage_039_universe_size_proxy.json
  - artifacts/freezes/m03_lineage_039_universe_size_proxy_development_contract.json
  - data/derived/intraday/train_15m_panel_extended.manifest.json
---

# Universe composition — Lineages 036 to 039

[[Lineage 035 - Leg Concentration]] raised risk-honest return 22% by holding eight legs per
side instead of four, and left one question open: **why**. If the answer is diversification,
a larger universe should help too. Four tests answer it, and the last two found things more
important than the question.

Operability — whether these names still exist forward — is in
[[Forward Universe Operability]].

## L036 — the leg effect is real but bounded

| book | legs 4 | best legs | improvement | 4/4 origins |
|---|---|---|---|---|
| [[Lineage 024 - Horizon Ridge]] | 6.13% (S 1.222) | 9 → 7.92% | **+29.2%** | yes |
| [[Lineage 026 - Idiosyncratic Gate]] | 7.08% (S 1.245) | 8 → **9.20%** (S 1.451) | **+30.0%** | yes |
| [[Lineage 028 - State Dependent Hold]] | **9.24%** (S 1.534) | **4** | 0% | — |

It **generalises to the two books without a state-dependent hold and reverses on the one that
has it.** L026 with eight legs reaches **9.20% at Sharpe 1.451**, walk-forward 1.409/1.579,
20/20 floors — nearly tying L028's 9.24% with a simpler mechanism.

Offered as a reading, not a result: L028 is already diversified across *time* through
overlapping vintages of different holds, and it deliberately concentrates when dispersion is
high — exactly when cross-sectional bets are most differentiated. More legs dilute the
concentration the design exists to exploit.

**This raises confidence in L035**, which was a single-book finding and now reproduces on an
independent book with a larger effect, while the one failure has a structural reason.

## L037 — universe scaling refuted

The panel was extended to **80 symbols** (1827 × 80 × 96, 65.2 with bars per day) by adding the
40 most liquid USDT perpetuals with ≥900 live TRAIN days.

| legs 8, zero funding | annual | Sharpe |
|---|---|---|
| frozen control | 6.97% | **1.279** |
| extended N=20 | 2.41% | 0.771 |
| extended N=30 | 2.97% | 0.903 |
| extended N=40 | 2.17% | 0.747 |
| extended N=50 | 1.79% | 0.591 |

**Every cell is far below the control.** Sharpe peaks mildly at N=30 then decays — echoing the
earlier 396-symbol breadth test's peak near 40–60 — but at absolute levels 30–50% lower. The
best extended configuration wins only 3 of 4 origins on return, 2 of 4 on Sharpe, fails to
improve both walk-forward halves, and misses 7 of 20 floors.

**Size is second order; composition dominates.** Ranking a wider pool by dollar volume pulled
in MATICUSDT, 1000SHIBUSDT, OPUSDT, APEUSDT and GALAUSDT — heavily traded but later-listed and
cycle-specific. **Volume is not quality**, now measured rather than assumed.

## L038 — the material risk, and its counter-evidence

If a volume-ranked universe is much worse than the frozen forty, is the frozen forty genuinely
better or hindsight-selected? A causal age-plus-liquidity rule discriminates — and **no rule
reproduces it**:

| rule (legs 4) | Sharpe |
|---|---|
| frozen control | **1.119** (1.279 at legs 8) |
| age 0 days | 0.706 |
| **age 200 days** | **0.998** |
| age 400 days | 0.641 |
| age 600 days | 0.668 |

Best rule reaches **78% of the control's Sharpe** and no rule beat it in more than 2 of 4
origins. And 24–38% of every rule-based universe's holdings fall *outside* the frozen forty, so
these are not noisy versions of it.

**Listing age is a real economic factor, and this is new.** Requiring 200 days of prior history
lifts Sharpe from 0.706 to 0.998 — a 41% improvement — while shrinking the universe from 19.4
to 17.3 names a day. Cross-sectional momentum works better on established assets. Beyond 200
days more age hurts again, because the universe shrinks below what eight legs and the campaign
floor need.

### The counter-evidence is close to decisive

The frozen forty does not merely *contain* failed assets — **it traded them into failure.**
`LUNAUSDT` was a live point-in-time member for **273 days, last on 2022-05-31**, straight
through the Terra collapse. `SRMUSDT` was a member for 31 days ending 2021-10-31, before FTX
took Serum with it. And `XEMUSDT`, though in the name list, **never once** entered the top-20
by liquidity.

A universe selected on realised performance would never hold a token that went to zero while it
was being traded. **The simple survivorship charge is close to refuted.**

### What remains, stated plainly

The composition advantage is **unexplained by any rule I can currently write**. The most likely
reason: the frozen forty are large-capitalisation majors, while volume rank pulls in
high-turnover mid caps where momentum is weaker. Listing age captures part of that and
measurably helps; it does not capture capitalisation, and this project has no market-cap data.

**Severity.** The simple survivorship charge is close to refuted, but the risk is **not**
closed. LUNAUSDT rules out cherry-picking on realised performance; it does not rule out
**composition** bias, **selection** bias, or **partial** survivorship. The list was still fixed
by someone with knowledge of the period, and the likeliest explanation — capitalisation —
requires data this project does not have. It stays an **open bias**, on the books. See
D-032 in [[Decisions]] and [[Risks]].

## L039 — it is largely a SIZE effect, and L038's headline was leg-mismatched

L038 ranked by **turnover**. L037 had already measured that *volume is not quality*, so the
discriminator L038 never tested was **size, measured independently of activity**. Two proxies, both
computable from the panel in hand, neither ever used as a universe criterion here:
**`TICKET`** = quote volume / trade count (mean notional per trade — a mid cap matches a major's
dollar volume with ten times the trades), **`DEPTH`** = quote volume / mean |daily return| (inverse
Amihud: dollars per unit of price movement), and **`SIZE`** = their rank average, declared in
advance so a composite could not be assembled after seeing which single proxy won. Age 200d is
inherited from L038's measurement and **not re-searched**.

Sharpe fractions against the control **at the same leg count**:

| best cell per proxy | return | Sharpe | × control | holdings inside the frozen forty |
|---|---|---|---|---|
| `LIQ_N20_legs4` (the L038 rule) | 5.04% | 0.998 | 0.892 | 0.752 |
| `TICKET_N30_legs4` | 5.63% | 1.140 | 1.019 | 0.620 |
| `DEPTH_N30_legs4` | 6.16% | 1.159 | 1.036 | 0.648 |
| **`SIZE_N30_legs4`** | **6.52%** | **1.227** | **1.097** | 0.643 |
| `SIZE_N20_legs4` | 5.60% | 1.179 | **1.054** | **0.784** |

Control: 4 legs 5.57% / Sharpe 1.119; 8 legs 6.97% / 1.279.

**C1 (explanation) is satisfied** by `SIZE_N20_legs4` — 105% of control Sharpe at matched legs with
78.4% of holdings inside the frozen forty. **C2 (promotion-grade) is not**: best is 2 of 4 rolling
origins, and partial improvement was predeclared as failure. **My prediction was wrong in the
direction that matters** — I recorded that the size proxies would beat liquidity but would *not*
clear 95%. They cleared it, and a search that found more than its author predicted was not steered.

**`SUPERSEDED` — the 78% figure.** `LIQ_N20_legs4` reproduces L038's `age200_N20_legs4` at Sharpe
**0.998 exactly**, validating this harness against its predecessor. But L038 divided that
**four-leg** Sharpe by the **eight-leg** control to get "78%". Like for like it is **89.2%**. The
"no causal rule reproduces it" conclusion rested on a comparison across leg counts.

**The honest boundary.** At **8 legs** — what the runtime operates — every rule universe loses
(best 0.832×), and the direction reverses: on the frozen universe more legs help (1.119 → 1.279),
on every rule universe more legs hurt (`SIZE_N20`: 1.179 → 0.851). L036 tested the leg effect
across three *books* but always on the same *universe*. It does not survive a change of universe,
so **the +22% leg gain looks like a property of the frozen composition rather than of the
mechanism** — which concentrates the candidate's dependence on that composition in two places
instead of one. Composition bias is **reduced and precisely scoped, not eliminated**.

What would be wrong: quietly reporting frozen-panel numbers without this caveat, or switching
to a rule-based universe because it is more principled when it measurably performs worse. Both
are dishonest, in opposite directions.

## L040 — the cap is validated, and the runtime was running the wrong rule

The cap `POINT_IN_TIME_SIZE = 20` had never been varied, though from 2021 the pool printed 37–40
names a day and exactly 20 were used. Nine cells of cap × legs, each at its own risk-honest
gross: **none satisfies the predeclared criterion** (best reach 2 of 4 origins where 3 were
required). The inherited pair is validated by a test that could have overturned it, and no weaker
criterion was sought afterwards.

Diagnostic that promotes nothing: within the rule-built family **10 legs is the best count at
every cap** (7.03 / 9.13 / 7.77 against 5.78 / 6.30 / 6.06 at eight). That does not contradict
L035's cliff — it explains it. L035 tested ten legs against 18.17 names, a demand ratio of 1.10;
at N=25 the same ten legs sit at 0.85. **The invariant is the demand ratio, not the integer.**

**The by-product matters more than the verdict.** The `N20_legs8` cell is the *same* cap and legs
as the control, differing only in that membership was rebuilt by the runtime's rule rather than
read from the frozen array — and it gives **5.78% against 7.49%**, Sharpe 1.186 against 1.367. So
**93.6% cell agreement is not economic equivalence**, and a 6.4% disagreement was worth 23% of
return.

Reverse-engineering against the frozen array as ground truth — **PnL never consulted**, which is
what makes searching legitimate here — recovered two missing conditions: **≥90 days of listing
history** and printing on every day of the ranking window. Agreement rises to **0.978**, Jaccard
to **0.953**, names/day to 18.20 against the frozen 18.17, and the economics to **7.45% — 98.1%
of the gap closed**.

**And it converges with L038**, which measured independently that requiring listing history lifts
Sharpe from 0.706 to 0.998. The frozen rule *contained* that requirement. Two routes to the same
factor: the frozen forty is **large-capitalisation majors with established listing history**, and
both halves are now measured. Detail in
[[artifacts/results/m08_universe_cap_and_the_recovered_rule|the cap and the recovered rule]].

## The forward universe

Whether these forty names still exist, what the seven that do not were worth, and the
eligible-names-per-day risk metric that investigation turned up, are in
[[Forward Universe Operability]]. The short version: the design margin **equals** the post-2020
regime rather than beating it, two of my own conclusions there were **retracted**, and the
surviving finding is that eligible names per day drives this book's economics at **r = +0.919**.
