# The cost and liquidity model, checked against real order books for the first time

Date: 2026-08-02. Agent: Claude Code.
Data: public Binance Vision `bookDepth` and `bookTicker`, 2023-06, read-only and
unauthenticated. **186 files, 587.7 MB, 185 checksum-verified.** No credentials, no
account, no orders, no mainnet trading surface. Raw archives live under `data/`,
which is gitignored; only manifests and results are versioned.
Results `0f4f226e…` (depth), `b2acff24…` (spread), `620eecd8…` (manifest).

## Why this needed doing

Every economic figure this project has produced rests on two numbers that were
assumed and never measured: a **1 bp baseline half-spread** (2 bp adverse), charged
uniformly from BTCUSDT to TRBUSDT, and a liquidity bound of **0.25% of the trailing
20-window 10th-percentile execution quote volume** standing in for real depth. If
either were optimistic, the returns and the capacity claims would both be wrong.

## Liquidity: the sizing rule is conservative

Resting notional within 1% of mid, sampled roughly every 43 seconds inside the
exact 00:30–04:15 UTC execution window, 12 symbols spanning the liquidity spectrum
of the traded universe, 14 days.

| Symbol | p05 depth within 1% | Leg at $100k | Share | Leg at $1m | Share |
| --- | --- | --- | --- | --- | --- |
| BTCUSDT | $74,235,652 | $1,250 | 0.00% | $12,500 | 0.02% |
| ETHUSDT | $39,805,230 | $1,250 | 0.00% | $12,500 | 0.03% |
| XRPUSDT | $3,830,354 | $1,250 | 0.03% | $12,500 | 0.33% |
| SOLUSDT | $1,412,417 | $1,250 | 0.09% | $12,500 | 0.89% |
| ADAUSDT | $1,406,215 | $1,250 | 0.09% | $12,500 | 0.89% |
| FTMUSDT | $753,448 | $1,250 | 0.17% | $12,500 | 1.66% |
| WAVESUSDT | $285,226 | $1,250 | 0.44% | $12,500 | 4.38% |
| SNXUSDT | $234,587 | $1,250 | 0.53% | $12,500 | 5.33% |
| KAVAUSDT | $222,806 | $1,250 | 0.56% | $12,500 | 5.61% |
| **TRBUSDT** | **$101,510** | $1,250 | 1.23% | $12,500 | **12.31%** |

At $100k every leg is at most 1.23% of the thin-tail depth. At $1m only TRBUSDT
exceeds 10%, and the engine spreads each leg across sixteen slices, so per-slice it
is roughly 0.8%. **The capacity claims survive contact with real books.** That was a
genuine open risk and it is now closed.

## Spread: conservative overall, optimistic on exactly two names

Time-weighted quoted half-spread inside the same window.

| Symbol | Measured half-spread | Against the 1 bp charge |
| --- | --- | --- |
| BTCUSDT | **0.019 bp** | 0.02× |
| SOLUSDT | 0.242 bp | 0.24× |
| WAVESUSDT | 0.330 bp | 0.33× |
| KAVAUSDT | 0.500 bp | 0.50× |
| FTMUSDT | 1.587 bp | 1.59× |
| **TRBUSDT** | **4.325 bp** | **4.33×** |

The flat charge massively overcharges liquid names — BTCUSDT is fifty-three times
tighter than modelled — and undercharges only the two thinnest. On a
liquidity-weighted basis the assumption is roughly right and errs conservative.

A second conservatism surfaced alongside it: the engine charges a **5.5 bp taker
fee** while the closed Demo preflight recorded **4 bp taker at tier 0**. So a liquid
name really costs about 4 + 0.02 + slippage per side against 8.0 charged.

## What this changes

Both validations move in the candidate's favour. The economics are, if anything,
**understated** rather than inflated, which is the opposite of the risk being tested
for and materially de-risks Lineage-024.

The one genuine caution is compositional rather than aggregate. FTMUSDT and TRBUSDT
are the two names where the model undercharges, and both have appeared as top PnL
contributors in replay results — FTMUSDT as the best symbol for Lineage-024 baseline
and TRBUSDT for Lineage-021 at $1m. PnL earned in the names whose real costs exceed
the model deserves a haircut that a flat cost model does not apply.

Scope limits, stated rather than buried: one month, twelve symbols for depth and six
for spread, and quoted spread is not realised slippage. Depth is a resting snapshot
and does not model consumption and replenishment during execution. None of this is a
substitute for forward measurement.

## What is not concluded

Nothing here promotes anything, and none of it addresses the intraday reversal. That
signal needs a passive fill model, and quoted spread alone does not give fill
probability or adverse selection. The measured half-spreads make it worse rather
than better: at 0.019 bp on BTCUSDT there is almost no spread to capture passively,
so the 1.92 bp gross edge would have to survive a 4 bp round-trip maker fee with
essentially no spread income. That line stays closed.
