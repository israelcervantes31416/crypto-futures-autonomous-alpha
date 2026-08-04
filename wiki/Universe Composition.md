---
id: universe-composition
type: mechanism
status: open-question-with-material-risk
updated: 2026-08-03
sources:
  - artifacts/results/m03_lineage_036_legs_generality.json
  - artifacts/results/m03_lineage_037_universe_scaling.json
  - artifacts/results/m03_lineage_038_universe_by_rule.json
  - data/derived/intraday/train_15m_panel_extended.manifest.json
---

# Universe composition — Lineages 036 to 038

[[Lineage 035 - Leg Concentration]] raised risk-honest return 22% by holding eight legs per
side instead of four, and left one question open: **why**. If the answer is diversification,
a larger universe should help too. Three tests answer it, and the third found something more
important than the question.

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

What would be wrong: quietly reporting frozen-panel numbers without this caveat, or switching
to a rule-based universe because it is more principled when it measurably performs worse. Both
are dishonest, in opposite directions.

## The forward universe, measured — and the risk gets specific

MISSION-08 Phase B asked the operational version of the question, because the runtime starts
settling in weeks and nobody had checked whether the list it trades still exists. Detail in
[[artifacts/results/m08_forward_universe_survival_and_delisting_exposure|survival and delisting exposure]].

**Seven of the forty are gone** on post-seal data: EOSUSDT, FTMUSDT, LUNAUSDT, MKRUSDT,
SRMUSDT, WAVESUSDT and XEMUSDT. Three are not listed at all; four are listed and print no
volume.

**The design margin improved, and that was not obvious.** TRAIN averaged 18.17 live names per
day because most of the forty had not listed yet in 2020–21. Forward, all **33 survivors are
live simultaneously**, so the top-20 rule is saturated every day: eight legs per side demands
16 of 20 names, a ratio of **0.800** against TRAIN's **0.881**. The leg cliff L035 located at
ten legs is *further away* forward than it was in sample. That is evidence for the current
choice and **not** a licence to raise it — nine legs would demand 18 of 20 and ten the whole
universe, which is the L022 failure region.

**But the economics they carried is large.** Re-running the operating candidate with those
seven struck from membership, so the book genuinely re-ranks over the survivors:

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
genuinely paid. It is not a better backtest and no such claim is made. It is an estimate of
forward-available economics, and the reasonable reading is that if replacement names behave like
the survivors rather than like the departed, forward economics sit nearer **5–6%** than 7.49%.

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
