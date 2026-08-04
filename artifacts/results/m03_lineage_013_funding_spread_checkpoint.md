# M03 checkpoint — Lineage-013 funding spread closed

Status: `DEVELOPMENT_FAIL_LINEAGE_CLOSED`

## Decision and evidence

The same-venue USDT/USDC funding differential is real but too small to operate as
a business. Baseline funding contributed +$179 and both the zero-funding
ablation (-$92) and direction inversion before costs (-$51) behaved correctly.
Nevertheless, total baseline PnL was only +$85 over two years (0.043% annualized)
and adverse execution lost $101. There were three campaigns, the second half was
negative, only 12/24 months were positive and conservative scalable capital was
$166,369 rather than the frozen $1 million.

The evaluation used 216 official checksummed archives and nine external
artifacts. Data manifest SHA is
`c1ee849e78931d63f71a02cf07bdd4243bf73097da63d7f382c037e996e5a8d8`;
result SHA is
`d4f822685e16cb9389eea05e85a1b5164727bbc4bef6d5ed918610c95822b066`.
No 2026 rate/price, credential, Demo state change, order, TEST or CONFIRMATION was
used.

## Opinion, criticism and opportunity

Multi-Assets Mode would solve collateral netting but cannot enlarge a 0.04%
annualized edge. Testing Demo after this failure would be operational work with
no economic candidate, so it is explicitly skipped. The realized adverse margin
buffer exceeded 16x, but robust liquidation safety does not rescue negligible
expectation. Lowering the entry threshold or increasing leverage after observing
the spread would be retrospective rescue.

The useful conclusion is that same-asset relative value needs a larger structural
premium than stablecoin funding dispersion. The next candidate should maximize
liquidity and operational simplicity while accepting a measured directional risk
premium, rather than repeatedly paying complexity for near-zero neutrality.

## Autonomous actions and next priority

Codex froze, acquired, normalized documented timestamp jitter, modeled both quote
currencies and collateral factors, ran all controls, disclosed the weak result
and closed the lineage. Next priority: a BTC-only long/flat trend-risk-premium
candidate with bounded notional, standard USD-M cross margin and a clean 2026
temporal gate.

`independent_cross_agent_reproduction = PENDING`
