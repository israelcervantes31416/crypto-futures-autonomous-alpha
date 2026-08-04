# M03 checkpoint — Lineage-014 BTC long/flat closed

Status: `DEVELOPMENT_FAIL_LINEAGE_CLOSED`

## Decision and opinion

The 50/200 long/flat filter did not turn BTCUSDT perpetual beta into a defensible
bot. Baseline earned $16,135 over four years (4.03% annualized) but Sharpe was
0.129 and maximum drawdown 47.5%; the first half lost $25,325 and only 7/16
quarters were positive. Always-long earned more with a worse 63.4% drawdown, so
the frozen benchmark-improvement gate also failed.

The diagnostic is economically sharp: with funding zeroed, the same causal
price path earned $48,396, while actual long-perpetual funding cost $32,262. The
short/flat inversion lost and capacity/margin passed. The candidate therefore
failed because its instrument expression surrendered most of the price premium,
not because of liquidity or liquidation.

## Provenance, criticism and opportunity

Contract SHA is `316f9561e59ed86c30c2ed8662bdfa66b145489179fbdeb4c98991e6e96d7138`;
external result SHA is
`d59e1d8117f24b6d69ff6d21dd7342adecd620f16e048b74ca0df69c3a22732b`.
No 2026, validation, TEST or CONFIRMATION was opened.

Changing moving averages after the result would be tuning. A structurally new
expression is justified: use spot for the conditional long and a smaller
perpetual short to receive funding, reduce beta and keep the futures wallet fully
collateralized. This combines separately understood trend and carry mechanisms
without pretending the failed long-perp contract passed.

## Autonomous actions and next priority

Codex froze one classical rule, implemented causal execution/funding, risk,
capacity, benchmark, inversion and delay, and closed every failed floor. Next
priority is a new conditional partial cash-and-carry lineage using checksummed
spot/perpetual hourly data and reserving 2026.

`independent_cross_agent_reproduction = PENDING`
