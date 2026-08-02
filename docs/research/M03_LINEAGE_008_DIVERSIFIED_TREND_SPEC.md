# M03 Lineage-008 — diversified causal trend

## Economic hypothesis

Persistent crypto price moves create a directional, non-carry return source that
can complement funding carry. A slow equal-horizon ensemble should need fewer
assumptions and less turnover than another cross-sectional ranking model. The
hypothesis is rejected unless price PnL—not funding—survives multiple assets,
regimes, adverse costs and a one-day operational delay.

## Fixed DEVELOPMENT contract

- Venue/data proxy: checksummed public Bybit linear perpetual daily klines and
  funding for ADA, BCH, BNB, BTC, DOGE, ETH, LINK, LTC, SOL and XRP.
- Read only timestamps `< 2025-01-01T00:00:00Z`. Data from 2025 is forbidden even
  though the source manifests contain later DEVELOPMENT rows from an older
  lineage.
- `2021` supplies causal warmup only. Economic score is
  `[2022-01-01, 2025-01-01)`.
- No B24/B10, Lineage-007 2025, TEST, CONFIRMATION, credential, account, order,
  Demo, capital, shadow or persistent process may be opened.
- Reference capital $100,000. No economic compounding and no leverage rescue.

## Candidate fixed before result

At each UTC Monday open, using data available through the prior daily close:

1. for each eligible symbol, compute signs of 20-, 60- and 120-day close returns;
2. average the three signs, producing exposure score in
   `{-1, -1/3, 1/3, 1}`;
3. compute trailing 28-day close-return volatility through the prior close;
4. allocate `10% * score * clip(2% / daily_volatility, 0.5, 1.5)`;
5. scale weights down proportionally only when total gross exceeds 100%; never
   scale up and cap every absolute symbol weight at 15%;
6. require 120 prior closes, 28 finite returns and prior 28-day median turnover
   of at least $5 million; otherwise remain flat in that symbol;
7. hold until the next weekly rebalance. A final flatten at the 2025 boundary is
   charged.

Price PnL is marked open-to-next-open. Funding at timestamps `(open_t,
open_{t+1}]` is paid by the position held through the interval, so a rebalance at
`open_{t+1}` cannot evade the boundary event. Positive funding means longs pay.
Missing funding inside an active interval fails closed; no imputation.

Costs are charged on absolute notional turnover, including final flatten:

- baseline: 15 bps;
- adverse: 30 bps.

## Predeclared falsification and floors

The baseline candidate is never replaced by the best stress. It passes only if:

- baseline and adverse net PnL are positive;
- both chronological halves and at least 2/3 calendar years are positive;
- at least 7/12 calendar quarters are positive;
- baseline daily Sharpe is at least 0.75 and profit factor at least 1.10;
- maximum drawdown is no more than 10% of reference capital;
- removing the best symbol and removing the best year each leave positive PnL;
- no symbol supplies more than 40% of positive aggregate PnL;
- total rebalances with changed exposure are at least 100 and every symbol has at
  least four nonzero-entry events;
- funding-zero PnL remains positive and at least 80% of baseline net PnL;
- one extra day of signal delay remains positive in both halves;
- inverted signals lose money before costs;
- p95 trade participation is at most 1% and worst trade participation at most 5%
  using only prior known 28-day median turnover.

Report long/short decomposition, gross/net exposure, turnover, funding, costs,
capacity, per-symbol/year/quarter PnL and every failed floor. A `NO_PASS` closes
this exact family without tuning on the observed result. A `PASS` permits
falsification and freeze work only; it is not promotion.
