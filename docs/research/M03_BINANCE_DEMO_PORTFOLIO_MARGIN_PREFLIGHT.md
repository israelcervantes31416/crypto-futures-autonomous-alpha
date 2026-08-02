# M03 Binance Demo Portfolio Margin preflight

Date: 2026-08-01
Phase: `DEVELOPMENT`
Decision: `DEMO_INSUFFICIENT_LINEAR_CARRY_ROUTE_REMAINS_CLOSED`

## Question

Can the authorized Binance Demo credentials resolve the account-specific
uncertainty that remained around Portfolio Margin netting, collateral haircuts,
fee tier and operational integration without touching production?

## Fixed safety contract

- Environment allowlist: `https://demo-fapi.binance.com` and
  `https://demo-api.binance.com` only.
- Method allowlist: `GET` only.
- Signed account calls: USD-M account/configuration/multi-asset mode/commission;
  Portfolio Margin account/balance/UM configuration/commission.
- Capability controls: a nonexistent `/papi` route and the Demo collateral-rate
  route distinguish structured API support from a catchall response.
- Prohibited: production hosts, orders, transfers, leverage or mode changes,
  raw responses, balances, positions, signatures, credential serialization and
  persistent processes.
- The external credential file is read in memory only. Its values are never
  printed, logged, copied, versioned or written to artifacts/wiki.

The official USD-M documentation identifies `demo-fapi.binance.com` as the
testnet REST base and distinguishes signed `USER_DATA` from `TRADE`. The current
official catalog classifies Portfolio Margin account, balance, configuration and
commission queries as `GET USER_DATA`.

## Decision rule

USD-M integration is available only if all four signed calls return structured
JSON. Portfolio Margin is available only if its four signed calls return
structured JSON and do not collide with the negative control. A shared non-JSON
`ok` response is routing/catchall evidence, not endpoint support.

## Result and transfer boundary

- Signed USD-M Demo integration passed. Account configuration exposed fee tier
  0, BTCUSDT maker 0.000200, taker 0.000400 and Multi-Assets mode false.
- All four signed `/papi` calls returned the same non-JSON `ok` as the impossible
  negative-control route. They did not expose Portfolio Margin schemas or data.
- Demo `/sapi/v1/portfolio/collateralRate` returned HTTP 404.
- Transferable: HMAC signing, server-time synchronization, Demo host routing,
  response parsing and fail-closed secret handling.
- Not transferable: production Portfolio Margin eligibility/mode, risk netting,
  collateral tiers/haircuts, production fee tier, maintenance and liquidation.

Authoritative redacted result:
`artifacts/preflight/m03_binance_demo_pm_preflight.json`, SHA-256
`2e1404c6fccb70925d5c19283a240b8ec8b4e3ce594a1038317aac2e063acaee`.

## Economic consequence

Lineage-005 seven-day carry produced +$10,833.97 baseline (2.196% annualized)
and +$9,465.26 adverse (1.919%). Its standalone short loss reached 155.1% of
reset margin. The previously fixed fully funded safety scaling (~48.8%) reduces
those annualized returns to about 1.07% and 0.94% before unmodeled custody,
stablecoin, ADL, outage and opportunity costs.

The Demo fee observation does not rescue that capital efficiency and cannot be
substituted for a production fee tier. Portfolio Margin could improve netting,
but its best-case value is too small and too dependent on account/venue risk to
justify requesting production credentials now. No Lineage-010 is created.

## Exact production datum deliberately not requested

If a future carry design first clears a materially higher fully funded return
hurdle, the missing production evidence would be:

1. actual Portfolio Margin eligibility/mode and account schema;
2. applicable collateral tier/haircut and UM leverage brackets;
3. actual maker/taker commission tier; and
4. documented or observed maintenance/netting for the intended spot-long / UM-short portfolio.

The minimum account access would be an IP-restricted production API key with
`USER_DATA` only and `TRADE`/withdrawals disabled, allowlisted to the corresponding
`GET /papi` account/balance/config/commission/leverage-bracket and collateral-rate
queries. Read-only access can resolve eligibility and settings, but an empty
account cannot by itself prove portfolio netting under representative positions.
No such access is requested at this checkpoint because it would not change the
decision to keep the current carry route closed.

Official references:

- https://developers.binance.com/en/docs/products/derivatives-trading-usds-futures/general-info
- https://developers.binance.com/en/docs/catalog
- https://developers.binance.com/en/docs/llms.txt
