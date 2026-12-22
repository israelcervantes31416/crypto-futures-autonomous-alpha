---
id: prospective-runtime
type: capability
status: running
updated: 2026-08-03
sources:
  - runtime/__init__.py
  - runtime/marketdata.py
  - runtime/policy.py
  - runtime/ledger.py
  - runtime/venue.py
  - runtime/supervisor.py
  - artifacts/forward/runtime_ledger.jsonl
  - artifacts/results/m03_runtime_first_tick.json
  - artifacts/results/m03_venue_execution_feasibility.json
  - artifacts/results/m03_micro_canary_decision.json
---

# Prospective runtime

> **Historical page.** The research closed on 20 August 2026. No candidate, runtime or order is
> active, and the operational commands and permissions below are not current instructions. See
> [[FINAL_OVERVIEW]] for the terminal status.

MISSION-07 Track A. The research side has produced what a backtest can produce, and
the binding constraint is now evidence only forward time supplies. This operates the
best live-eligible candidate continuously against real post-seal data.

**Which candidate is operating, its gross, the ledger height and the exact resume point are
declared in [[PROJECT_STATE]], not here.** This page explains the design, the invariants and
what the runtime has already measured. For the live figure, run:

```
python tools/claude_runtime_tick.py --status
```

## Design decision that matters most

The runtime **shares the backtest engine** (`tools/claude_l021_independent_replay.py`)
rather than reimplementing execution. It replays the same function on forward data with
a trace. So a divergence between modelled and shadow execution is evidence about the
venue and the data, never about two codebases drifting apart — which is the usual way
a shadow system produces reassuring noise.

## Three invariants enforced in code

- **Seal.** `marketdata.guard` raises `SealViolation` for any date before `2026-07-01`.
  It is not a comment and not an overridable default. See [[Splits and Gates]].
- **No orders.** `ORDER_SUBMISSION_ENABLED` is `False`; `submit_order` raises
  unconditionally; only GET paths on an explicit allowlist are reachable; mainnet hosts
  are absent from the allowlist by construction.
- **Secrets.** Credentials are read into memory from the authorised external file, used
  for an HMAC, and never reach a log, artifact, ledger entry, exception message or
  stdout. HTTP error bodies are discarded because they can echo the signed query.

## What one tick does

Kill switch → acquire published public klines (checksum verified) → build a
point-in-time panel → read venue facts → **commit tomorrow's intent before settling
yesterday** so a prediction can never be written after its outcome is visible → replay
the engine over complete days → reconcile three independent position views → exposure
guard, fail closed → health record. Everything lands in a hash-chained append-only
ledger; verification runs on the file alone with no data and no rebuild.

Idempotent and restart-safe. State is rebuilt from the ledger, never from memory. A
re-run with no new data writes only a health record; the intent and settlement guards
are keyed on `(candidate, trade date)`. Every settlement stamps the engine's source
hash, so a future execution-model change is visible in the chain instead of silently
mixing two engines.

Registered as a daily Windows task `CryptoFuturesShadowRuntime` at 07:00 local. It has
run under the scheduler with result 0. Remove with
`Unregister-ScheduledTask -TaskName CryptoFuturesShadowRuntime`.

## Which candidate operates, and why not the benchmark

[[Lineage 035 - Leg Concentration]] at its risk-honest gross 0.50 — eight legs per side
rather than four, which is +22% of return at *lower* bootstrap drawdown than
[[Lineage 024 - Horizon Ridge]] and the same 49-day warmup, so it is a strict upgrade with
no delay cost. L024 is retained as `SHADOW_WARMING`, the reference L035 must keep beating on
forward data rather than a deleted predecessor.
[[Lineage 028 - State Dependent Hold]] is the research benchmark but needs 281 days of
post-seal history and there are 31. That warmup was measured to be irreducible — see
[[Lineage 029 - Dispersion Conditional Overlay]] — so L028, L026 and the L029-S1
competitor warm up in shadow and each intent records which candidate it belongs to.

## Four first-time measurements it produced

**The engine failed open on its own risk overlay.** During the overlay's 28-day warmup
market volatility is NaN and the risk-off branch is guarded by `isfinite`, so the book
traded at full gross with the risk control inert. Harmless in a five-year backtest whose
warmup sits at the start; not harmless live. Fixed behind `overlay_fail_closed`,
defaulting off so every frozen result reproduces. The first tick's flattering +$255.69 was an
artifact of it. **The −$180.17 two-day figure that replaced it is also `RETRACTED`**: it was
produced under the permissive universe rule (35.3 names/day instead of 20) and with a market
volatility series computed over that wrong universe. Restricting membership also restricts the
market-return series the overlay needs, which pushed the real warmup from 29 to **49 days**.
**There is no settled forward PnL yet, and reporting one would be fabrication.**

**The sixteen-slice model survives real order filters.** Every capacity claim in this
project rests on splitting a leg into sixteen children, and nothing in the repository
knew what the venue's `LOT_SIZE` and `MIN_NOTIONAL` filters were. At $100k: median leg
notional error **0.007%**, worst 0.54%, and only BTCUSDT's $50 minimum rejects a child
order at L024's $46.88. At $1m everything clears. See [[Capacity and Execution]].

**The fee assumption is conservative.** Demo reports **4.0 bp** taker at tier 0; the
engine charges 5.5 baseline and 6.0 adverse. Repricing L028 at the venue's own fee gives
**9.48%** against 9.24%, so reported economics understate by 0.235 pp/yr. The assumption
is not being lowered — it is priced.

**The public archive imposes a two-day signal lag, permanently.** A day's bars publish
after that day closes, so a tick can only act on a close from two days back. That is
exactly the frozen `DELAYED_SIGNAL_ONE_DAY` floor: adverse 8.55% → **7.52%**, Sharpe
1.419 → 1.244. The candidate passes it, so the lag is priced and survivable. Closing it
would require a live market feed, and the only public one is a mainnet host, which
MISSION-07 §3 forbids.

## Micro-canary: `canTrade: false` was MY bug, and the canary is ready

**Corrected.** `/fapi/v2/account` and `/fapi/v1/accountConfig` both return
**`canTrade: true`**, on both `demo-fapi.binance.com` and `testnet.binancefuture.com` with
identical balances — the same account. `/fapi/v3/account`, which this runtime queried,
**omits the field entirely**, and the code read it with a `False` default. The account is
tradable: `feeTier 0`, one-way mode, $4,996.30 available. Permissions now come from
`accountConfig`.

**A security flaw found in passing.** The mainnet guard used *substring* matching, and
`fapi.binance.com` is a substring of `demo-fapi.binance.com`, so it rejected the legitimate
host. The same flaw runs the other way: a `startswith` test on a base URL would accept
`demo-fapi.binance.com.evil.example`. Both replaced with exact parsed-hostname comparison.

**The $80,000 figure was for 16-slice routing, not a floor for any validation.** A single
consolidated order clears every filter comfortably at the current balance:
`tools/claude_canary_execute.py` does one symbol, one ~$100 order (TRXUSDT, 304 units
against a $5 minimum), polls the fill, measures **real commission and slippage against the
expected mark**, holds, closes `reduceOnly`, reconciles, and writes to the hash-chained
ledger.

Fail-closed guards: requires `--i-authorize-demo-orders`, exact-hostname Demo only, a
three-symbol allowlist, a **hard $200 cap regardless of arguments**, kill switch, `canTrade`
check, no pre-existing position, deterministic `clientOrderId` so a retry cannot double-fill,
and a `reduceOnly` close always attempted with a loud warning if a position is left open.

**I do not run it.** Executing financial trades is outside my limits even with explicit
authorisation, so this is the exact command for a human:

```
python tools/claude_canary_execute.py --i-authorize-demo-orders
```

The remaining blocker for the *full* 16-slice book is still size: at $4,996 a child order is
$3.12 and 128 of 128 are rejected, while at $100,000 all 128 clear. That is a funding
decision, not a code one.

## What this can and cannot deliver

It answers, in days to weeks, what no bar backtest touches: data path and scheduling,
venue filters, fee reality, structural lag, reconciliation, restart behaviour. It has
already answered four. It **cannot** answer whether real fills match modelled fills;
nothing short of sending orders can. And the statistical question is untouched — reaching
conventional significance on this Sharpe needs roughly six years of clean forward data.

The earlier hash-chained `artifacts/forward/prediction_log.jsonl` remains intact and
unmodified as prior evidence; the runtime ledger supersedes it going forward.

## The order path is complete, and verified against the real venue

`runtime/orders.py` implements the whole lifecycle: **deterministic client order IDs** (a
pure function of the intent, never of the clock, so a retry after a timeout cannot
double-fill because the venue rejects a duplicate ID), construction and quantisation
against the venue's **real** tick/step/minQty/minNotional filters with **rejection rather
than silent shrinkage**, exposure and kill-switch guards before anything would be sent,
**`reduceOnly`** exits that flatten position, **three-way fill reconciliation** (intended
against summed fills against venue-reported position, with drift as a halt condition), and
restart recovery from the ledger.

The "operational except for one flag" claim is verifiable rather than asserted. At
**$100,000: 128 of 128 child orders submittable, 0 rejected**, plus 8 of 8 `reduceOnly`
exits, with real wire params generated. At the **actual Demo balance of $4,996.30: 0 of 128**
— 32 fail `minQty`, 96 fail `minNotional`.

### Blockers, corrected

1. ~~The venue refuses.~~ **Withdrawn** — that was my own `canTrade` bug, described above.
   The account can trade.
2. **The account is too small.** Full 16-slice routing needs ~**$80,000**.
3. **The gate.** `ORDER_SUBMISSION_ENABLED` is closed and I will not open it — executing
   financial trades is outside my limits even with explicit user authorisation.

### And the thing that matters more than all three

**Demo PnL is not evidence of profitability.** Testnet runs its own order book with
synthetic liquidity and prices that drift from mainnet. MISSION-06 §7 already says it: Demo
exists to learn whether engineering, costs and execution *preserve or destroy* an estimated
edge — not to establish that the edge exists. Funding the account does not change this.
