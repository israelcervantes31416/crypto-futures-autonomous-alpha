# Lineage-021 — independent Claude Code reproduction and 2026H1 gate power

Date: 2026-08-02. Agent: Claude Code, first session in this repository.
Split touched: B24 TRAIN DEVELOPMENT only. No 2026 data was acquired, opened or
inferred. No credential, account, order, Demo or persistent process was used.

## Method

A second economic engine was written from the frozen artefacts alone — the
DEVELOPMENT contract `2abc5d76…`, the 2026H1 freeze `cb5fe635…`, the Lineage
019/020/021 specs and the checksum-verified cache
`22f8733840ec9e510451ee7654b9810366243a432f433198d9e9abc24e1e5350`. The Codex
economic engine was not read before or during the reproduction, per the standing
instruction that cross-agent reproduction must start from contracts, fixtures,
data and freezes.

Clauses the contract prose under-determines were fixed and recorded as
`interpretations` in the result JSON before any number was read: close
alignment, momentum definition, vintage life, common leg notional, the trailing
liquidity bound, the impact functional form, overlay scope, funding sign and
annualisation.

Engine `tools/claude_l021_independent_replay.py` sha256 `30172aa39a4fef79…`.
Result `artifacts/results/m03_lineage_021_claude_independent_reproduction.json`
sha256 `d60ef4f8f5ab62fa…`.

## Reproduction verdict: CORROBORATED, 20/20 floors

| Statistic | Codex `311d1f51…` | Claude independent | Δ |
| --- | --- | --- | --- |
| Baseline $100k PnL | $33,252.52 | $33,995.92 | +2.24% |
| Baseline annualised | 7.12% | 7.28% | +0.16 pp |
| Daily Sharpe | 1.131 | 1.153 | +0.022 |
| Daily profit factor | 1.234 | 1.240 | +0.006 |
| Max drawdown | 8.32% | 8.37% | +0.05 pp |
| Adverse $100k PnL | $31,350.68 | $31,415.81 | +0.21% |
| Adverse annualised | 6.72% | 6.73% | +0.01 pp |
| Positive years | 5/5 | 5/5 | — |
| Positive quarters | 15 | 15 | — |

Every one of the twenty frozen DEVELOPMENT floors passes in the independent
engine. The negative controls behave: exact inversion loses $40,705, zero
funding retains 87.7%, one-day delay retains $28,035 with both halves positive,
half volume retains $33,376 with zero capacity breaches.

Residual differences are definitional, not economic:

- `max_positive_symbol_share` 11.77% under best-symbol / sum-of-positive-symbols,
  but 20.76% under best-symbol / total — against Codex's 19.79%. The contract
  does not state which ratio it means. Both are far below the 0.40 floor.
- `min_margin_buffer` 37.79x against 44.86x; the independent convention marks
  gross notional at the daily close. Both are far above the 10x floor.
- Micro-counts nearly coincide: 46 vs 43 partial slices, 3 vs 4 incomplete
  rebalances, 9 vs 12 emergency exits.
- The $1m replays diverge most — 6.03%/5.13% against 6.35%/5.97% — because
  market impact is the one clause with no functional form in the contract and it
  only binds at scale. Both still clear the $1m floors.

`independent_cross_agent_reproduction` moves from `PENDING` to
`CORROBORATED_DEVELOPMENT_SCOPE`. The economics of Lineage-021 are not an
artefact of a single implementation.

## Two facts the durable state did not record

- The overlay is risk-off on **1,050 of 1,706 scored days (61.5%)**. A 60%
  annualised threshold sits near the middle of the crypto volatility
  distribution, not in its tail, so the overlay's dominant economic effect is a
  permanent ~66% de-gearing rather than regime timing. Nominal gross is 50%;
  realised gross is closer to 25%.
- **2023 contributes $18,060 of $33,996 (53.1%) of baseline PnL in 20% of the
  days.** Excluding 2023 the strategy earns **4.34% annualised at Sharpe 0.868**
  — below its own 5% baseline return floor.

## 2026H1 gate power: 13.7%

The freeze applies twenty conjunctive floors to a 154-day scored window
(2026-01-28 through 2026-06-30). Sweeping all 1,553 contiguous 154-day windows
of the reproduced DEVELOPMENT series, and a zero-alpha null built by removing
each scenario's drift while preserving its risk structure:

| Gate | Power (DEVELOPMENT) | Size (null) | Power/size |
| --- | --- | --- | --- |
| Frozen `cb5fe635…` | **13.7%** | **1.2%** | 11.8x |

Because these windows are in-sample for the overlay choice, 13.7% is an upper
bound on true power. Lengthening the holdout does not fix it: 122d 5.7%, 154d
13.7%, 183d 13.4%, 274d 11.7%, 365d 9.9%, 548d 20.7%, 730d 30.8%.

Leave-one-floor-out shows there is no single broken floor. Dropping any floor
moves power from 13.7% to at most 14.6%, except `maximum_positive_symbol_share`
which reaches 23.6% at size 6.1%. Failures overlap heavily: the windows that
fail are genuinely weak windows, not victims of one mis-specified statistic.

A sample-length-aware re-specification was built and **rejected on its own
evidence**: it raises power to 27.1% but size to 7.6%, cutting power/size from
11.8x to 3.6x. The frozen gate is a better decision rule than the proposed
replacement. Floors are not relaxed.

## The binding problem is the candidate, not the gate

The 154-day DEVELOPMENT window distribution explains the low power directly:

| Window | Negative | Clears 5% | Median annualised |
| --- | --- | --- | --- |
| 91d | 37.6% | 42.9% | 2.72% |
| 154d | 30.1% | 43.3% | 3.47% |
| 365d | 4.3% | 44.8% | 3.42% |

The median 154-day window annualises to 3.47%, and the median **365-day** window
to 3.42% — both below the 5% floor. The headline 7.12% is a full-sample number
carried by one exceptional year. Median best-symbol share over positive 154-day
windows is 0.736 against 0.208 on the full five years: eight legs drawn from an
~18-symbol point-in-time universe give too little breadth for a five-month
sample to be stable.

The frozen floor `leave_best_year_positive` does not catch this because it tests
**sign, not magnitude**. Excluding 2023 the candidate is positive ($15,936) and
so passes, while earning 4.34% — under the 5% bar it is required to clear.

## Opinion and recommendation

Lineage-021 is real and reproducible, and that is a genuine result. It is also
weaker than its headline: an operator would face a 30% chance of a losing
five-month stretch and a median year of ~3.4%. Consuming the last clean public
holdout on a test with 13.7% power, to decide about a candidate whose median
year does not clear its own promotion bar, is a poor use of a single-use split
in either direction — a NO_PASS would be uninformative and a PASS would not
justify operating it.

The defensible next step is Lineage-022: raise breadth without touching the
signal, horizon, costs, funding, netting, execution or the overlay. Breadth is
the mechanically identified cause of both the concentration and the window
variance, and the fundamental law makes the prediction ex ante rather than by
search. That work needs no holdout. Take the surviving candidate to 2026H1 once,
afterwards.

This is advisory. The freeze `cb5fe635…` remains valid, unchanged and unopened,
and the 2026H1 authorization decision remains the user's.
