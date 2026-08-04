# M03 lineage-004: single-venue cash-and-carry feasibility screen

Status: `CLOSED_DEVELOPMENT_CONTROL_FAIL`

## Economic hypothesis

Positive perpetual funding is a payment from leveraged longs to shorts. A long-spot,
short-perpetual pair can collect that payment while removing most outright market
direction. The signal must be based only on funding settled before the UTC day on
which the pair is entered. This is structurally distinct from lineage-003, which
tested persistence of the funding *difference* between two perpetual venues.

This first screen is deliberately funding-only. It can reject the mechanism but
cannot qualify a candidate: a passing result still requires causal spot/perpetual
prices, basis PnL, executable timestamps, fees, slippage, venue constraints,
capital/margin use, liquidation distance, and a ledger.

## Open DEVELOPMENT data

- Bybit public linear-perpetual funding events only.
- UTC interval `[2021-01-01, 2025-12-08)`.
- BTC, ETH, SOL, XRP, DOGE, ADA, BNB, LINK, LTC, and BCH against USDT.
- Dataset manifest SHA-256:
  `5164b7b02a07c1e57a1ce81e7ce876e77460d6863c95a1c1b9482b89922435bb`.
- No 2026 data, sealed holdout, credential, or order endpoint may be read.
- B10 VALIDATION is consumed/prohibited; B10 TEST and CONFIRMATION remain sealed.

## Predeclared screen

- Reference capital: $100,000.
- Ten fixed $10,000 symbol slots; no reallocation from unavailable symbols.
- An active slot uses $5,000 spot notional and $5,000 short-perpetual notional.
- Forecast: mean of the prior 1, 3, or 7 complete UTC days of settled funding.
- Enter/retain only when forecast is positive and above 0, 2, or 5 bps/day.
- Minimum hold after entry: 1, 7, or 28 days.
- Grid: 27 configurations; no fitted weights or symbol selection.
- Baseline transition cost: 18 bps of slot capital on entry and again on exit
  (36 bps pair round trip). Adverse transition cost: 25 bps (50 bps round trip).
- Funding for the entry day is earned only after a signal formed from earlier days.
- Mandatory terminal close is charged.

## Controls and kill rules

- Exact position-sign inversion must lose on a persistent positive synthetic rate.
- Independently time-permuted funding by symbol must have non-positive net PnL;
  otherwise the lagged-persistence signal has not been identified.
- Higher transition cost cannot improve net PnL.
- At least 9/27 configurations must be positive.
- Best baseline and adverse-cost results must be positive.
- Both chronological halves and at least 3/5 calendar years must be positive.
- Leave-best-symbol and leave-best-month PnL must remain positive.
- Maximum profitable-symbol contribution must not exceed 40% of total net PnL.

Failure closes lineage-004 without acquiring spot/perpetual prices. Passing only
authorizes a deeper DEVELOPMENT replay; it does not authorize SELECTION, TEST,
CONFIRMATION, or any trading connectivity.
