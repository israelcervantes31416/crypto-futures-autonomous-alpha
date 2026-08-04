# M03 checkpoint — Lineages 015–021

Date: 2026-08-01

Status: `AWAITING_LINEAGE_021_SELECTION_2026H1_AUTHORIZATION`

## Closed falsifications

- Lineage-015 conditional BTC partial carry: `DEVELOPMENT_FAIL`; $39,062 net,
  9.77% annual, but Sharpe 0.66, PF 1.15, only 7 positive quarters, ~$69k
  capacity and 9.47x maintenance buffer. Contract `4e5da0fa…`; external result
  SHA-256 `86e3bfade22150de088f67cc3e33a9a50b19733f74199d5609a9ed28101b1c24`.
- Lineage-016 BTC/ETH relative trend: `DEVELOPMENT_FAIL`; $5,549 net, 1.39%
  annual, Sharpe 0.05, first half negative and DD 31.08%. Contract `2b397823…`;
  result `4d959e76138830bdf3d7cd7bff7c5bcbe9767528a0afd11d8f022a90fb6905b7`.
- Lineage-017 Bybit spot/perp cross-sectional basis: `DEVELOPMENT_FAIL`;
  $39k gross price/funding could not cover $178k turnover costs, leaving
  -$138.7k and ~$22.8k capacity. Contract `3de7ada8…`; result
  `4f413f7e78c58a8ac971aa6b92da87669e6d38e35f27b899bb5424ebf7c3eba2`.
- Lineage-018 replicated broad momentum on Bybit: all non-capacity floors passed
  ($33,879, 8.61%, Sharpe 1.27, PF 1.73, DD 5.29%, 4/4 years), but worst hourly
  participation limited scale to ~$139k. Contract `bcb9e663…`; result
  `2d1db85f5b49d9bc6e37f4e29eb0a2eda125506c1cbeed1542d650795d2b7484`.
- Lineage-019 unchanged Binance replication: $41,314, 8.85%, 5/5 years and
  controls survived, but failed 11/12 quarters, 17.64% DD and $100k single-bar
  capacity. Contract `0d1fa8da…`; result
  `1fa9837d1e4824aa8b1704d06aa0e07315a0dc07394b2c87a0f88d46a27bdcf7`.
- Lineage-020 account netting plus 16 slices solved direct $1m capacity and
  reached 13 quarters, but remained `DEVELOPMENT_FAIL`: daily PF 1.185 and DD
  16.97%. Its first invocation aborted before metrics/output on a live data gap;
  the replacement contract `9c713254…` preserved that fact and froze a 10%
  adverse emergency exit before the successful replay. Result
  `ee663de6f5e6658942cfc15d74a65485bc452a59872dcf0bf5b54b46ba6d1acf`.

## Development candidate

Lineage-021 adds one causal account-wide risk rule selected after five disclosed
TRAIN diagnostics: use 28 prior market-median returns; above 60% annualized
volatility, multiply aggregate desired gross by 0.25. It passed 20/20 frozen
floors:

- $100k baseline: +$33,252.52; 7.12% annual; Sharpe 1.131; daily PF 1.234;
  8.32% DD; both halves; 5/5 years; 15 positive quarters; max symbol 19.79%.
- $100k adverse: +$31,350.68; 6.72% annual; PF 1.220; 8.39% DD; minimum margin
  buffer 44.86x.
- $1m baseline/adverse: 6.35%/5.97% annual; 4.46%/4.81% DD; zero capacity
  breaches. Half volume remained +$31,868; zero funding retained $29,124; exact
  gross inversion lost $35,153; delayed adverse kept both halves positive.
- Risk-off was active 1,053 days with 47 state transitions. Baseline executed
  ~$6.20m over five years; 43 partial slices, four unfilled daily rebalances and
  12 fail-closed emergency exits were fully included.

Contract SHA-256:
`2abc5d7652f351cdd94f858119eef884e08759c5ef8a96ad36c4bf50d0d9ba28`.
External result SHA-256:
`311d1f5114862380b3fed5012527139d6a24f02b8d5653f40b975ec35027238b`.
External baseline ledger SHA-256:
`60abf806262065fe772c9120cb90070085e689bf464701824e405d42e6bb8873`.

## Gate and opinion

The candidate is the strongest non-carry DEVELOPMENT evidence in this project,
but the risk overlay and threshold were selected on TRAIN. The 2020–2024 result
is therefore not sufficient to claim a profitable bot. The correct next action
is one clean public Binance 2026H1 SELECTION, not more TRAIN tuning.

Freeze `M03-LINEAGE-021-SELECTION-2026H1` is SHA-256
`cb5fe635a970ffcc237a6b64637e1f607d4c947c95f88baee2c34b6ff0081899`.
Scope is public 2026-01-01 through 2026-07-01 exclusive, exact 40-symbol
allowlist, identical candidate/costs/execution/risk and eight scenarios. It is
`SEALED_UNACQUIRED_AWAITING_HUMAN_AUTHORIZATION`. Existing 2025, B24/B10 sealed
files, TEST and CONFIRMATION remain unopened/prohibited.

`independent_cross_agent_reproduction = PENDING`.
