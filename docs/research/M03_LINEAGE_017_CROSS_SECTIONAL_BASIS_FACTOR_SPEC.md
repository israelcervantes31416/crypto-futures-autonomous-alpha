# M03 Lineage-017 — cross-sectional basis factor

Date frozen before replay: 2026-08-01

Status: `DEVELOPMENT_PREDECLARED`

Canonical DEVELOPMENT contract SHA-256:
`3de7ada8b8b15198930525ff4e3511006e3ff4e78ef96c7a93f4cb556c1041d6`

## Scientific decision

The next mechanism is the published cross-sectional crypto-futures basis factor,
not another trend or unconditional carry variant. Research on major crypto
futures reports that contracts with high spot-minus-futures basis outperform low
basis contracts and that the daily holding period is materially stronger than
weekly or monthly variants. The paper is motivation; Bybit 2022–2025 is the
independent DEVELOPMENT falsification venue.

At each UTC day open, rank the prior completed day's
`(spot_close - linear_perp_close) / linear_perp_close`. Long the highest third
and short the lowest third, with equal dollars inside each side, at least two
symbols per side and six eligible symbols. Each side receives 50% of fixed
$100,000 capital. Rebalance daily without compounding. There is no parameter
grid, leverage, stop, regime filter or use of later observations.

## Data and causality

- Existing Bybit V5 public kline manifest SHA-256
  `7cc536b76ad324133ba3d018d3678ad5b7296e17ef5847ac0018b49fbc65bb48`
  and funding manifest SHA-256
  `5164b7b02a07c1e57a1ce81e7ce876e77460d6863c95a1c1b9482b89922435bb`.
- Dynamic eligibility requires the prior spot/perp close, current perp open, the
  live day's high/low, and 28 prior completed days of positive perp turnover.
  A missing next open while a position is live fails closed; it is never used to
  admit a symbol.
- Score from 2022-01-01; final flat at the 2025-12-07 open. This Bybit history is
  already open DEVELOPMENT, not a Binance sealed split.
- Funding strictly inside an open-to-open holding interval is settled using the
  signed position and public event rate. Events exactly at the execution
  boundary are excluded because daily bars cannot prove event/fill order.
- Binance 2026 remains `SEALED_UNACQUIRED`; TEST and CONFIRMATION remain sealed.

## Economics, risk and immutable floors

Baseline/adverse cost is 10/20 bps per position delta. Each delta is capped at
0.25% of the prior 28-day median perp turnover. Daily high/low simultaneously
stress losing legs against a 5% maintenance proxy.

All floors must pass: positive baseline/adverse PnL; annualized return at least
8%/5%; baseline Sharpe at least 0.80 and profit factor at least 1.10; maximum
drawdown at most 15%; both halves, at least 3/4 years and 10 quarters positive;
leave-best-year and leave-best-symbol positive; maximum positive-symbol share at
most 35%; at least 500 nonzero allocations; zero-funding retains at least 80% of
positive baseline PnL; exact signal inversion loses before costs; an extra
one-day signal delay remains positive in both halves after adverse costs; no
capacity breach, at least $5 million scalable capital, minimum adverse margin
buffer 5x, and component/exposure ledgers reconcile below $0.01.

Failure closes the exact factor without Binance 2026. A pass freezes the
candidate and stops for explicit SELECTION authorization. No result may alter
this contract.

`independent_cross_agent_reproduction = PENDING`.

## Source

- https://onlinelibrary.wiley.com/doi/10.1002/fut.22425
