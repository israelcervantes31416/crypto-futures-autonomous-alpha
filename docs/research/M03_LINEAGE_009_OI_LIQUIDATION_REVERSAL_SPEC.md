# M03 Lineage-009 — OI liquidation-shock reversal

## Hypothesis

A large price move accompanied by an unusually severe fall in open interest is
more consistent with forced position liquidation than with new informed risk.
The temporary price-pressure component may revert over the next four hours. This
is a directional, non-carry microstructure hypothesis; funding is an explicit
cashflow, never the signal or intended source of return.

## Fixed DEVELOPMENT boundary

- Only the ten checksummed B33 DEVELOPMENT 5-minute panels in
  `data/derived/b33/development`, interval
  `[2021-12-01, 2024-01-01)`.
- Symbols: ADA, AVAX, BNB, BTC, DOGE, ETH, LINK, LTC, SOL and XRP USDT perps.
- B33 SELECTION, B24/B10 consumed splits, Lineage-007 2025, TEST and CONFIRMATION
  are prohibited and not loaded.
- Public historical data only; no credentials, account/order endpoint, Demo,
  capital, shadow or persistent process.

## Candidate fixed before observation

At each completed UTC hour (the `:55` bar close), using only information then
available:

1. lag open interest by one completed 5-minute bar and compute its 4-hour change;
2. compare that change with its prior, excluding-current 28-day distribution of
   hourly 4-hour changes; an OI shock is at or below the causal 5th percentile and
   strictly negative;
3. compute the 4-hour close return and normalize it by trailing 28-day 5-minute
   realized volatility scaled to four hours;
4. require absolute normalized price shock at least 1.5;
5. enter opposite the price move at the next 5-minute open; hold exactly 4 hours
   and exit at the next open. A symbol cannot overlap itself.

Notional is fixed at $5,000 per campaign and at most one campaign per symbol, so
portfolio gross cannot exceed 50% of $100,000 reference capital. No proceeds,
profit or unused capacity are reallocated.

## Execution and accounting

- Baseline per side: fee 5.5 bps, half-spread 1 bp, slippage 1.5 bps and
  `10*sqrt(participation)` bps impact.
- Adverse per side: fee 7 bps, half-spread 2 bps, slippage 3 bps and
  `20*sqrt(participation)` bps impact.
- Capacity cap 2% of the last causally closed 5-minute quote volume. Partial fills
  are rejected rather than treated as the fixed-notional candidate.
- Funding strictly after entry and through exit is settled with the last
  completed mark. Funding absence is zero only when no scheduled event exists;
  source timestamps are preserved.
- Price costs modify fill prices once; fees are separate cash debits. Every
  campaign reconciles price, funding and fees.

## Immutable DEVELOPMENT floors

- baseline and adverse PnL positive; baseline PF at least 1.15;
- at least 100 campaigns, both chronological halves positive and at least 5/9
  calendar quarters positive;
- leave-best trade/day/week/month/symbol positive;
- maximum month and symbol shares each at most 35%;
- maximum drawdown at most 15% and daily ES97.5 at most 2.5%;
- zero-funding ablation retains at least 90% of positive baseline PnL;
- inverted direction loses before costs;
- 15-minute extra entry/exit delay remains positive in both halves;
- shifting the OI series forward by seven days (a timing placebo) does not retain
  more than 50% of positive baseline PnL;
- no capacity rejection, p95 participation at most 1%, worst at most 2%.

Report long/short, price/funding/cost, activity and risk decomposition. No stress
can replace the baseline candidate. `NO_PASS` closes the family; `PASS` permits
additional falsification, not SELECTION or promotion.
