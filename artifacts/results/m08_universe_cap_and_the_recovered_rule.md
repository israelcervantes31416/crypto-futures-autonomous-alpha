# The cap is validated, and the runtime was running the wrong universe rule

MISSION-08 Phase B, second round. Lineage-040 asked a question and answered it `NO_PASS`. Its
by-product is more important than its answer.

Contract: `artifacts/freezes/m03_lineage_040_universe_cap_and_legs_development_contract.json`,
committed before a number was computed.
Results: `m03_lineage_040_universe_cap_and_legs.json`, `m08_membership_rule_recovery.json`.
TRAIN plus already-acquired post-seal data. No network beyond the authorised Demo GET
allowlist, no credentials exposed, no sealed window.

---

## Part 1 — Lineage-040: the inherited pair survives a test that could have overturned it

Two integers govern this book's universe. L035 examined `legs_per_side` against a **fixed**
top-20 cap. The cap itself was inherited and never varied — and from 2021 the frozen pool
printed 37–40 names a day while exactly 20 were used, so 17–20 majors from the same
size-selected pool were discarded daily.

The reproduction gate passed first: rebuilt N=20 membership at **0.9356 agreement, 0.8709
Jaccard**. Then the surface, each cell at its own risk-honest gross:

| cell | names/day | ratio | gross | annual | Sharpe | p95 DD | walk-forward | origins r/s |
|---|---|---|---|---|---|---|---|---|
| **control (frozen array)** | 18.17 | 0.88 | 0.50 | **7.49%** | **1.367** | 8.60% | 1.231 / 1.544 | — |
| N20 legs8 | 19.18 | 0.83 | 0.40 | 5.78% | 1.186 | 9.26% | 0.925 / 1.465 | 0 / 0 |
| N20 legs9 | 19.18 | 0.94 | 0.40 | 4.50% | 1.007 | 8.95% | 0.655 / 1.351 | 0 / 0 |
| N20 legs10 | 19.18 | 1.04 | 0.60 | 7.03% | 1.228 | 9.25% | 1.220 / 1.289 | 2 / 2 |
| N25 legs8 | 23.51 | 0.68 | 0.40 | 6.30% | 1.168 | 8.98% | 0.883 / 1.485 | 0 / 1 |
| N25 legs9 | 23.51 | 0.77 | 0.50 | 7.28% | 1.177 | 9.74% | 0.904 / 1.465 | 0 / 0 |
| N25 legs10 | 23.51 | 0.85 | 0.60 | **9.13%** | 1.340 | 9.46% | 1.206 / 1.482 | 1 / 0 |
| N30 legs8 | 27.74 | 0.58 | 0.40 | 6.06% | 1.135 | 9.89% | 0.687 / 1.636 | 0 / 1 |
| N30 legs9 | 27.74 | 0.65 | 0.40 | 5.14% | 1.031 | 9.85% | 0.507 / 1.586 | 0 / 1 |
| N30 legs10 | 27.74 | 0.72 | 0.50 | 7.77% | **1.365** | 8.86% | 1.043 / 1.687 | 1 / 1 |

**`NO_PASS`. No cell satisfies C1** — the best manage 2 of 4 origins where 3 were required, and
none clears the full conjunction. Per the reading rule recorded before the numbers arrived: the
inherited pair (N=20, legs=8) is validated by a test that could have overturned it, and I do not
go looking for a weaker criterion.

**Diagnostic, promoting nothing** (C2 as predeclared): within the rule-built family, **10 legs is
the best leg count at every cap** — 7.03 / 9.13 / 7.77 against 5.78 / 6.30 / 6.06 at eight legs.
That does not contradict L035's cliff; it explains it. L035 tested ten legs against the frozen
array's 18.17 names, a demand ratio of 1.10 — infeasible. At N=25 the same ten legs sit at ratio
0.85, which is roughly where eight legs sat on the frozen array. **The leg count that works is
the one the universe can support**, and the demand ratio is the invariant, not the integer.

---

## Part 2 — the by-product: 93.6% membership agreement is *not* economic equivalence

Look at the second row of that table. `N20_legs8` is the **same cap and the same leg count** as
the control, differing only in that membership was rebuilt by the runtime's rule instead of read
from the frozen array. It produces **5.78% against 7.49%**, Sharpe **1.186 against 1.367**, and
walk-forward **0.925/1.465 against 1.231/1.544**.

**A 6.4% cell disagreement costs 23% of the candidate's return.** And the runtime uses that
rebuilt rule for both its intent and its settlement path.

### Recovering the missing condition

This is reverse-engineering against a known ground truth — the objective is agreement with the
frozen membership array and **PnL is never consulted**, so it cannot overfit returns. That is
what makes searching here legitimate where a return search would not be.

The rebuild admitted ~1 extra name a day (19.11 vs 18.17), so the frozen rule almost certainly
carried an eligibility condition. Seventeen candidates were enumerated, each with an economic
reading, all reported:

| variant | agreement | Jaccard | names/day |
|---|---|---|---|
| incumbent (liquidity rank, 30d median) | 0.9365 | 0.8725 | 19.11 |
| rank on mean / sum / last | 0.9232 / 0.9261 / 0.8823 | 0.848 / 0.853 / 0.776 | ~19.1 |
| window 20 / 60 / 90 | 0.9214 / 0.9140 / 0.8903 | 0.844 / 0.831 / 0.789 | ~19.1 |
| full ranking window required | 0.9489 | 0.8953 | 18.87 |
| prior history ≥ 60d | 0.9620 | 0.9203 | 18.49 |
| **prior history ≥ 90d + full window** | **0.9781** | **0.9529** | **18.20** |
| prior history ≥ 120d | 0.9663 | 0.9279 | 17.86 |
| prior history ≥ 180d | 0.9397 | 0.8722 | 17.15 |

The frozen rule required roughly **90 days of prior listing history** plus printing on every day
of the ranking window. Names per day lands at **18.20** against the frozen **18.17**.

### And it closes the economic gap

Checked *after* the reconstruction was chosen on agreement, so the choice cannot have been made
on returns:

| membership source | names/day | gross | annual | Sharpe | p95 DD |
|---|---|---|---|---|---|
| frozen array | 18.17 | 0.50 | **7.49%** | **1.367** | 8.67% |
| incumbent rule (what the runtime ran) | 19.11 | 0.40 | 5.78% | 1.187 | 9.16% |
| **recovered rule** | 18.20 | 0.50 | **7.45%** | **1.369** | 8.89% |

**98.1% of the gap closed.**

### It converges with an independent measurement

Lineage-038 measured, from a completely different direction, that requiring prior listing history
lifts cross-sectional momentum Sharpe from 0.706 to 0.998. The frozen rule turns out to
**contain** such a requirement. Two routes arriving at the same economic factor is further
explanation of the composition advantage, alongside the size effect L039 found. The frozen forty
was not a mystery: it is **large-capitalisation majors with established listing history**, and
both halves of that are now measured.

---

## What was fixed, and honestly what it is worth

The runtime's rule now carries both recovered conditions. Listing age comes from the venue's own
`onboardDate` via `exchangeInfo` — already on the GET allowlist — rather than from counting
printed days inside the panel, because **a panel-relative count can never reach 90 inside a
32-day forward window: measured, a naive port gives 0.00 names per day.** A test pins that reason
so it cannot be "simplified" back.

Live now: `listing ages: venue_onboard_dates, median 2504d`.

**What this is worth, stated without inflation:**

- **Forward today: no-op.** Median listing age of the surviving names is 2,504 days. The gate
  binds on nobody, so this does not recover 23% of forward return and claiming it would be false.
- **Backtest fidelity: material.** Any engine run through the runtime's rule now reproduces the
  frozen array at 0.978/0.953 and 7.45% instead of 0.936/0.872 and 5.78%. Model-versus-shadow
  cross-validation — the measurement this project plans to make once the ledger grows — was going
  to be biased by 23% for a reason unrelated to alpha or the venue. That is now removed.
- **Hardening: real but contingent.** If a pool name ever resumes after a long gap, or the pool is
  ever extended, the gate binds correctly instead of admitting a freshly-printing name.
- **Observability:** `listing_age_source` is recorded in every `HEALTH` entry, so if the venue
  becomes unreachable and the gate silently stops applying, the chain shows it.

The timing is the fortunate part: no candidate has reached warmup, so nothing has settled, and
the forward record starts on the corrected rule rather than being spliced.
