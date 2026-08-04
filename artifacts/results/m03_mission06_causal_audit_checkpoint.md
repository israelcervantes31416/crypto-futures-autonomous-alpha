# MISSION-06 integration, causal execution audit and corrected reality check

Date: 2026-08-02. Agent: Claude Code. B24 TRAIN only. No 2026 data acquired,
opened or inferred. Freeze `cb5fe635…` untouched. No Demo call, no persistent
process, no capital.
Results `79c248bf…` (causal audit), `033d77f6…` (engine reality check),
`43e7a042…` (fast holds).

## Mandate delta integrated

MISSION-06 is recorded in `CLAUDE.md`, `AGENTS.md` and [[Missions]] without
duplicating its text. The one change that alters authority is **§7**: Binance
Demo/Testnet reversible work and persistent processes for read-only collection,
prospective replay or shadow are now the agent's call, with no real capital, no
mainnet, secrets in memory only, and every process stoppable and restartable.

State contradictions resolved. Both authority files still declared
`SEARCH_TERMINATED`, p = 0.137 and negative expected search value, and both still
carried `independent_cross_agent_reproduction = PENDING`. The `Lineage-024`
identifier collision is settled: the ID belongs **only** to the horizon ridge
(contract `0ba606fd…`); the discarded blind-combination proposal never held one.

## §8.2 was right, and it was a real bug

The engine sized every 15-minute child order against **that same bar's** quote
volume, which is not known until the bar closes. The serious consequence was not
PnL bias. Realised participation was then measured against the same perfectly
known volume, so it was bounded by the 2% cap by construction and
`capacity_breaches` could never be non-zero — **one of the twenty frozen floors
was a tautology that could not fail.**

The corrected router sizes the request against the trailing median of the same
slice index over the prior 20 days, which respects intraday volume seasonality
and is knowable in advance, and caps the fill at what the bar actually printed,
because no order can trade more than the market prints. Unfilled quantity carries
forward, which is where thin bars actually cost money.

**Economically inert.** L024 baseline $45,711.00 → $45,711.00; L021
$33,995.92 → $33,995.92; max participation 2.00%; zero breaches; partial slices
unchanged. The binding constraint was never the participation cap but the
position-size liquidity bound of 0.25% of the trailing 10th-percentile volume,
which bites far earlier — only 46 to 105 partial slices occur in five years.

An intermediate diagnostic that removed the realised cap as well showed 48–61%
participation and 42–94 breaches. That variant permits orders larger than the
market printed, which is physically impossible, so it measures appetite rather
than outcome and is not evidence of a capacity failure. **My first reading of it
as "capacity claims destroyed" was wrong and is corrected here.**

Durable consequence: the alpha never depended on the look-ahead, capacity claims
survive, and `one_million_zero_capacity_breaches` should stop being counted as one
of the twenty independent floors.

## §8.5 was right, and it changes the headline number

The first reality check ran on a tail-spread proxy with a flat 16 bp cost and no
impact, liquidity bound, slicing, funding or overlay. That proxy **undercharges
high-turnover configurations and misranks the very axis being searched**: it put
lookback 14 / hold 1 first, while the full engine puts that configuration at 6.18%
with Sharpe 0.769, drawdown 16.28% and 0.93% at $1m, against 9.79% and 1.189 for
hold 5. Its p-value was attached to the wrong object.

Recomputed on the **promotable engine's** daily series across the twenty (L, H)
pairs actually replayed through it, with causal volume sizing:

| | value |
| --- | --- |
| Single-configuration p | **0.0025** |
| Reality-check p over the engine search | **0.0295** |
| Effective independent tries | **12.0 of 20** |
| Conservative bound also charging the 144-cell scouting map | **0.083** |

Lineage-024's honest selection-adjusted p is therefore **0.030 to 0.083**, not the
0.187 previously published, and better than the 0.137 attributed to Lineage-021.
It remains TRAIN-selected and is not a clean out-of-sample result.

## Fast holds closed

The configurations the proxy favoured were replayed properly and fail: lookback 14
/ hold 1 returns 6.18% at Sharpe 0.769 with 16.28% drawdown and collapses to 0.93%
at $1m; lookback 10 / hold 1 returns 0.34%. Hold 5 remains the ridge optimum.

## What this leaves open

The overlay 28d/60%/0.25 was tuned for lookback 7 / hold 14 and inherited by
Lineage-024 unexamined. On the new configuration it costs **6.3 points of annual
return** — 16.07% without it against 9.79% with — to cut drawdown from 23.35% to
7.08%. Separately, the 50% gross fraction was inherited from Lineage-018 and never
re-derived: Lineage-024 uses only 7.08% of a 10% drawdown budget. Both are risk-
budget questions rather than signal fits, and both are addressed next.
