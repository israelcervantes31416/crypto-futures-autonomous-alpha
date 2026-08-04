# M03 Lineage-011 — COIN-M quarterly basis convergence

Status: `CLOSED_DEVELOPMENT_FAIL`

Date frozen before price acquisition: 2026-08-01

Canonical DEVELOPMENT contract SHA-256:
`29109c08f682c8edaf7466a7ed0be6cc0eeca714f2be6351b3ab14b3dc7e33dd`

## Hypothesis

Leveraged directional demand can keep a dated crypto future above spot. Buying
the coin and shorting an inverse COIN-M delivery contract locks that premium as
the basis converges, without perpetual funding. If `Q` coin is bought and inverse
USD face `N = Q * F0` is shorted, terminal USD value at convergence is:

`(Q + N * (1 / FT - 1 / F0)) * FT = Q * F0`.

The coin is transferred to the COIN-M wallet and is both the economic spot leg
and the short's collateral. This is a new delivery-basis mechanism, not a rescue
of Lineage-005 or Portfolio Margin.

External evidence motivates the mechanism but does not qualify it. Binance
documents COIN-M perpetual and delivery contracts, quarterly cash settlement in
coin, delivery fees for positions held through expiry, and no funding on dated
quarterlies. Empirical research reports large but time-varying crypto carry and
limits to arbitrage from collateral/margin frictions.

## Split and acquisition contract

Only public Binance archive files and their companion checksums may be acquired.
No credentials, account, orders or sealed data are used.

### DEVELOPMENT — allowed now

- Asset: BTC only.
- Spot: `BTCUSDT`, hourly klines.
- Delivery: the 18 exact `BTCUSD_YYMMDD` contracts from 2020Q3 through 2024Q4.
- Source: `data.binance.vision`, monthly COIN-M and spot hourly kline archives.
- Required horizon per delivery contract: at least 62 days before expiry through
  the bar used for the pre-expiry exit.
- Raw data, manifest and ledger stay outside Git under an explicit external data
  root. Only pointers, checksums and compact results are versioned.

### SEALED — prohibited now

- Every ETH delivery price and corresponding ETH spot bar, all dates. ETH is the
  predeclared cross-asset SELECTION holdout.
- Every BTC or ETH delivery/spot observation at or after `2025-01-01T00:00:00Z`.
  This is reserved for a later temporal boundary and is not made clean by the
  current experiment.
- TEST and CONFIRMATION from all prior missions.

Directory listings and filenames are metadata; price/volume content is evidence.
The exact contract lists are frozen in
`artifacts/freezes/m03_lineage_011_development_contract.json`.

## One candidate; no parameter search

- Reference capital: `$100,000`, fully funded, one BTC contract at a time.
- Expiry timestamp: contract date at `08:00 UTC`.
- Decision: close of the hourly bar ending exactly 60 days before expiry.
- Entry condition: simple annualized observed basis
  `(future_close / spot_close - 1) * 365.25 / DTE_days >= 10%`.
- If the condition fails, remain flat for that contract. No alternate threshold.
- Execution: buy spot at the next hourly open; after a one-hour internal-transfer
  delay, short the delivery future at the following hourly open.
- Hedge: round inverse USD face down to whole `$100` BTC contracts, never overhedge.
- Exit: buy back the future at the hourly open eight hours before expiry; after a
  one-hour return transfer, sell all resulting coin at the next spot hourly open.
- All fills are taker. Missing required bars or a delay beyond two hours fails the
  contract rather than filling from the future.
- No leverage, funding, borrowing, reinvestment, overlapping contracts or use of
  future volume.

## Costs and capacity

Baseline per fill:

- spot fee 10 bps and slippage 2 bps;
- COIN-M fee 5 bps and slippage 3 bps.

Adverse per fill:

- spot fee 10 bps and slippage 10 bps;
- COIN-M fee 5 bps and slippage 10 bps;
- six-hour transfer delay on entry and exit.

Capacity requires each spot and futures fill to be no more than 1% of the prior
closed hour's USD volume. COIN-M contract volume is converted with the fixed
`$100` face. Capacity is the smaller leg bound; the fill hour's completed volume
is unavailable at decision time and prohibited.

## Accounting and risk

- Spot purchase quantity includes fee and adverse buy slippage.
- Inverse short PnL in coin is `N * (1 / exit - 1 / entry)`.
- Futures fees are charged in coin; final coin is sold after the exit delay.
- Hourly equity marks coin at spot and the inverse short at the contemporaneous
  futures price. Ledger rows must reconcile final cash to less than `$0.01`.
- Conservative maintenance is 5% of inverse notional in coin. The minimum
  account-equity / maintenance ratio is recorded across future hourly highs.
- Emergency risk not in bars—venue failure, ADL, transfer suspension, settlement
  rule changes and custody—is an explicit residual, never called risk-free.

## DEVELOPMENT floors

All must pass under the single frozen rule:

1. at least 8 of 18 contracts entered;
2. baseline and adverse net PnL positive;
3. fixed-capital annualized return at least 6% baseline and 4% adverse;
4. at least 75% of entered contracts positive under adverse costs;
5. both chronological halves and at least 3 of the four full years 2021–2024
   positive under adverse costs;
6. maximum drawdown no more than 8%;
7. no single contract contributes more than 30% of positive baseline PnL;
8. reference capital passes capacity and conservative scalable capital is at
   least `$500,000`;
9. minimum maintenance buffer at least 10x;
10. reverse-position control loses money; and
11. 24-hour delayed entry and a 24-hour pre-expiry exit remain positive after
    adverse costs.

Failure closes Lineage-011 without reading ETH or 2025+. Passing freezes code,
candidate, costs, floors, DEVELOPMENT evidence and an exact ETH SELECTION scope,
then stops for explicit human authorization.

The frozen evaluation failed. The exact result and closure rationale are in
`artifacts/results/m03_lineage_011_quarterly_basis_checkpoint.md`. ETH and every
2025+ observation remain unacquired and prohibited for this lineage.

## Independent reproduction

`independent_cross_agent_reproduction = PENDING`. A later implementation should
receive this specification, checksummed inputs, fixtures and frozen outputs—not
the primary economic code as proof.

## Sources

- https://developers.binance.com/en/docs/catalog
- https://github.com/binance/binance-public-data
- https://academy.binance.com/en/articles/a-guide-to-trading-binance-quarterly-futures-contract
- https://www.bis.org/publ/work1087.htm
- https://doi.org/10.1002/fut.22305
