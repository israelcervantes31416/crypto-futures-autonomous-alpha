# M03 autonomous checkpoint — post-Selection direction

Date: 2026-08-01
Status: `AWAITING_READ_ONLY_ACCOUNT_AUTHORIZATION`

## Evidence and autonomous actions

1. Lineage-007 2025 SELECTION was authorized, opened once and closed `NO_PASS`.
   The positive +$1,170 baseline failed activity, quarterly consistency and XRP
   concentration floors. It was not retuned.
2. A distinct ten-asset weekly trend lineage was specified, implemented and
   falsified using only 2021–2024 DEVELOPMENT. It gained in aggregate but failed
   stability and risk catastrophically; Lineage-008 was closed.
3. A distinct 5-minute OI liquidation-reversal lineage was specified,
   implemented and falsified using only B33 DEVELOPMENT. Reversal and its
   inverted continuation control were both negative; Lineage-009 was closed.
4. The remaining repeatedly positive mechanism is Lineage-005 linear
   cash-and-carry. Its seven-day hardening retained +$10,834 baseline and +$9,465
   adverse with both halves positive, but standalone short loss reached 155% of
   its original margin. A fully funded buffer sufficient for the predeclared 50%
   loss ceiling reduces deployable pair size to at most about 48.8% of the old
   quantity, implying only about 1.07% baseline and 0.94% adverse annualized.
   That is positive but too thin to justify venue, custody and stablecoin risk as
   the main system.

## Opinion and criticism

The project does not currently have a promotable candidate. More price-signal
mining on the same panels has low expected value after independent trend,
cross-sectional, flow and OI mechanisms failed. Funding carry is genuine, but
the most attractive linear implementation depends on whether Binance actually
nets spot and USD-M risk, which collateral is eligible, and the account's live
maintenance/fee configuration. Public generic assumptions are the binding
uncertainty, not another backtest parameter.

Binance's current official docs expose Portfolio Margin account and balance as
signed `USER_DATA`. They label `/sapi/v1/portfolio/collateralRate` as
`MARKET_DATA`, but an unauthenticated GET returned `-2014 API-key format invalid`
without data. No credential was supplied and no account/order surface was used.
This mismatch makes further offline account claims unsafe.

## Hidden risks and opportunity

Exact eligibility, regional availability, collateral tiers, unified maintenance,
fee tier, borrow rules and whether spot gains protect a USD-M short are
account-specific. If read-only evidence rejects usable Portfolio Margin, linear
carry remains closed and the next rational route is prospective data or a new
venue/mechanism—not leverage or weaker floors. If it confirms conservative
netting, a new Lineage-010 can be specified before any Demo or capital use and
tested on clean Binance data.

## Strict human gate

The next highest-value action requires explicit authorization for a narrowly
scoped, read-only Binance account preflight using credentials with no `TRADE`
permission. Allowed calls would be predeclared `GET` account/balance/configuration
and collateral/fee queries only; no order, transfer, leverage change, Demo,
mainnet operation, capital or persistent process. Until authorized, the project
stops at `AWAITING_READ_ONLY_ACCOUNT_AUTHORIZATION`.
