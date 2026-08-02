# M03 checkpoint — Lineage-007 SELECTION 2025 consumed NO_PASS

Date: 2026-08-01
Status: `NO_PASS_LINEAGE_CLOSED_DEVELOPMENT_CONTINUES`
Independent reproduction: `PENDING`

## Decision and execution

Codex judged that the frozen 2025 SELECTION had higher marginal information
value than further stress on DEVELOPMENT 2021–2024. The user authorized one
exact opening. The one-shot runner verified the clean Git commit, authorization
record, canonical freeze, allowlisted inputs and absent outputs before acquiring
the frozen public-data scope and evaluating it once. Candidate parameters, code,
weights, costs, floors and seeds were unchanged.

Opening commit: `1696c097d9d4518ed13fd645f90aafb10e775591`
Canonical freeze: `5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433`
Data manifest: `78ce7b428bfceced4c34f22375c04f5108c760eaa9ad6701f9357e1dad92ebda`
Result: `230ee092da8b72ec31b81e9126ce1f954856594cca87fb2274873779bfabc1ff`
Consumption record: `5e7a44ec11d41620e8f83a86b5b4ae41f36525d56565c33fbefc3bbaaf0747ff`

## Economic evidence

At the frozen baseline cost, 2025 produced +$1,170.11 on $100,000 reference
capital, 1.17% annualized return, Sharpe 2.47, profit factor 1.846 and 0.269%
maximum drawdown. Both chronological halves were positive. At adverse cost it
retained +$930.34, Sharpe 1.81 and 0.292% drawdown. Capacity, face-value,
liquidation and structural-margin screens passed.

The candidate nevertheless failed its immutable promotion contract:

- only 2/4 quarters and 6/12 months were positive versus the 3-quarter floor;
- ETH was active 42 days versus the 90-day per-symbol floor;
- XRP supplied 71.07% of baseline PnL versus the 60% concentration ceiling.

Total activity was 314 active symbol-days, so only the per-symbol activity floor
failed. The funding-zero control lost $700.92 and sign inversion lost $2,584.85,
confirming that funding receipts—not mark/basis alpha—generated the positive PnL.

## Opinion, criticism and risks

The mechanism is real enough to remain economically interesting, but this frozen
portfolio is not robust enough to promote. A high Sharpe with only five entries,
six positive months and dominant XRP exposure is partly a smooth-cashflow
artifact. Retuning thresholds, weights or activity rules after seeing 2025 would
convert useful falsification into holdout optimization. Lineage-007 is therefore
closed, not repaired.

The residual risks—ADL, historical tiers, transfer/sweep failures, venue default
and extreme exit slippage—were not the cause of this NO_PASS; they would only
make promotion harder. B24/B10 TEST, CONFIRMATION and every operational surface
remain sealed.

## Autonomous next priority

Use only clean DEVELOPMENT to construct a distinct non-carry mechanism with
enough independent trades and assets to avoid the accounting smoothness and XRP
concentration exposed here. Predeclare an unobserved time/venue holdout before
acquisition. Do not use 2025 to tune any successor and do not reopen this runner.
