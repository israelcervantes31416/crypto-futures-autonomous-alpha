# M03 Lineage-006 — Binance capacity and liquidation operability screen

## Purpose

The immutable target-venue replay failed its three-positive-years floor despite
strong aggregate economics. Do not alter that result. Before deciding whether to
derive a new clean lineage or close the mechanism, test whether Binance capacity
and inverse-liquidation tails make further work economically worthwhile.

## Fixed screen

- Reuse the checksummed Binance kline/funding inputs and replay panel unchanged.
- Reference capital remains `$100,000`, equal across BTC/ETH/XRP.
- COIN-M contract face values fixed before capacity results:
  `BTCUSD_PERP=$100`, `ETHUSD_PERP=$10`, `XRPUSD_PERP=$10`.
- Validate those faces against every archive day: contract notional divided by
  reported base-asset volume and daily open must have p01–p99 inside `[0.5, 2.0]`.
- Capacity floors remain the predeclared Bybit floors: p95 entry ≤1%, worst entry
  ≤5%, p99 funding sweep ≤0.1%, worst funding sweep ≤1% for every symbol.
- Funding sweeps use spot quote turnover; inverse entries/exits use exact contract
  face × contract count.

For liquidation, retain the conservative rule that positive funding is swept out
and never supports margin, while negative funding and entry friction reduce coin
collateral. Solve the inverse-short maintenance boundary algebraically at a 5%
maintenance rate, more adverse than expected production tiers. At every observed
day the computed liquidation price must be at least 2× that day's recorded high,
and sleeve coin equity must stay positive.

This screen cannot rescue the immutable economic `NO_PASS`. Passing only means
the mechanism deserves a new lineage with a predeclared causal improvement and a
clean future evaluation. Failure closes Lineage-006 without leverage rescue.
