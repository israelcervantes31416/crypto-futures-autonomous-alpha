# M03 Lineage-005 — predeclared cross-collateral account-risk screen

## Decision and scope

The isolated-margin rebalance grid failed. Before mining another signal, test
whether the surviving equal-base cash-and-carry mechanism is structurally
solvent under a conservative cross-product collateral envelope. This is an
offline DEVELOPMENT falsification screen, not a Binance liquidation replica and
not evidence for SELECTION.

Portfolio Margin is assessed first because it can preserve the existing linear
spot/perpetual evidence. Inverse COIN-M remains untested until a clean inverse
contract/data specification exists; importing conclusions from the linear replay
would be invalid.

## Fixed inputs

- Existing checksummed Bybit open DEVELOPMENT funding and daily spot/linear kline
  manifests for `[2021-01-01, 2025-12-08)` only.
- Equal base quantity per symbol; $100,000 reference capital, ten equal sleeves,
  one half of each sleeve used to size the spot/perpetual pair.
- Haircuts: `1.00, 0.95, 0.90, 0.80, 0.50`.
- Maintenance-rate scenarios: `0.5%, 1%, 2%, 5%` of stressed perpetual notional.
- Baseline entry friction: 18 bps of sleeve capital.
- Core envelope: haircut at least 80% and maintenance rate at most 2%.
- Core pass: every core cell has account maintenance buffer at least 1.50,
  every individual sleeve buffer at least 1.00, and positive sleeve equity.

These rates are stress parameters, not claimed Binance tiers. They are fixed
before the result is generated and will not be retuned against it.

## Conservative path contract

For every held UTC day, jointly mark spot collateral at its daily low and the
short perpetual at its daily high. The extrema need not be synchronous, so this
is deliberately harsher than the daily replay. Exclude positive funding credits,
charge negative funding before the stress mark, and exclude undeployed capital
from aggregate buffers.

The model fails closed on missing/non-contiguous marks, invalid OHLC relations,
manifest drift, sealed data, credentials or order-endpoint use.

## Interpretation

- A fail rejects the generic cross-collateral architecture for this lineage.
- A pass means only `CONDITIONALLY_VIABLE`; it cannot qualify a candidate.
- Exact collateral eligibility/rates, maintenance tiers, netting, liquidation
  logic and account status remain account- and venue-specific. Binance documents
  secure `USER_DATA`/`TRADE` interfaces as requiring keys and signatures, which
  are outside current authorization.
- Event-time marks and a clean Binance or venue-independent replication remain
  mandatory before any freeze or SELECTION request.

Official documentation reviewed without calling endpoints:

- https://developers.binance.com/en/docs/products/derivatives-trading-portfolio-margin/general-info
- https://developers.binance.com/en/docs/products/derivatives-trading-portfolio-margin/quick-start
- https://developers.binance.com/en/docs/catalog

## Prohibited

No B10/B24 consumed VALIDATION reread, TEST, CONFIRMATION, Binance endpoint,
credential, Demo, mainnet, order, capital, persistent process or leverage rescue.
