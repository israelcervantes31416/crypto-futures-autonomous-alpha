# M02 DEVELOPMENT checkpoint

Status: `AWAITING_SELECTION_AUTHORIZATION`

Freeze: `M02-PRESELECTION-20260801-001`  
Freeze SHA-256: `25e854bb35a12d6ad0aad4e8f2b638eee55ce8c1d664a1b449ee64694705d687`

## Evidence

`M02-MH-PORTFOLIO-001` assigns equal capital to three cross-sectional sleeves:

- 7-day price momentum held 14 days;
- 28-day funding carry held 14 days;
- 7-day taker-flow surprise versus a causal 56-day own-history baseline, held 14 days.

All positions use daily overlapping vintages, two LONG and two SHORT legs per
sleeve, 50% combined gross, no leverage, common notional across sides, posterior
00:30 UTC execution, funding, fees, spread, slippage, square-root impact and
execution-bar capacity.

On B24 TRAIN 2020-2024, after costs: +81.05% fixed-capital cumulative return,
12.60% equivalent CAGR, 8.86% maximum drawdown, 1.30 daily Sharpe at zero rate,
5/5 positive years and 70% positive quarters. Removing the best month leaves
+64.32%; removing the best symbol leaves +63.17%. Adverse costs leave +76.40%.
The 14-day block bootstrap gives 99.94% positive terminal PnL and a 95th
percentile drawdown of 18.35%. Capacity has zero breaches through $250k reference
capital; $500k is not qualified.

The ledger has 20,284 rows, reconciles exactly to +$81,048.49 and remains local,
compressed and unversioned. Its SHA-256 is
`5e4e8ae23a4c7508e9f801bd4fd59416bf1787b811c04172a34c23df618a91f7`.

## Opinion

The edge is most plausibly a portfolio of persistent cross-sectional trends,
crowding compensation and dynamic aggressive-flow continuation. The economic
case comes from their low-to-moderate dependence, not from leverage or a single
backtest peak. Equal weights are preferable to fitted weights at this evidence
stage.

## Criticism of the approach

TRAIN influenced both mechanism and parameter choice across 228 configurations,
so its performance is discovery evidence, not a clean estimate. Daily 15-minute
aggregation cannot model order-book depth or intrabar path. The fixed-capital
replay is conservative but not a full compounding simulator. The B24 universe is
liquid and point-in-time monthly, yet its construction still carries exchange
and selection assumptions. Raw taker flow was initially confounded by static
asset identity and was correctly superseded after a placebo survived.

## Opportunities

The highest-value next information is the already sealed 2025 VALIDATION split,
not another TRAIN grid. If SELECTION passes, a shadow implementation can net
coincident sleeve orders and may lower costs without changing signals. A later
capacity study can add causal depth/book-ticker data before raising the $250k
ceiling.

## Hidden risks

Future universe membership metadata for 2025-2026 was visible during manifest
routing, although no future economic array was opened and membership was not
used for design. Delistings require adverse emergency exits. Short legs retain
gap risk; gross 50% and no leverage reduce but do not remove it. Only 70% of
TRAIN quarters are positive. Independent cross-agent reproduction remains
`PENDING`.

## Concrete improvements made

The engine now sizes on trailing 00:30 execution-bar liquidity rather than daily
volume, preserves LONG/SHORT notional neutrality, models capacity at actual
fills, exposes a reconciled ledger, parameterizes costs and capital, supplies a
capacity curve, uses deterministic block bootstrap and fails closed on sealed
splits. Thirty economic fixtures plus five M02 tests pass.

## Autonomous actions

I closed reversal, redundant premium and raw-flow lines; rejected daily-volume
liquidity results as inflated; added and falsified flow-surprise controls; chose
an equal-weight three-sleeve portfolio; capped qualified capital at $250k;
created a one-shot authorized SELECTION runner; and froze code, data, costs,
metrics, floors, seeds and research budget. No subagent, credential, endpoint,
persistent process, Demo, mainnet, capital or sealed economic array was used.

## Recommended next priority

Obtain explicit authorization to open B24 VALIDATION exactly once and run the
frozen SELECTION with SHA-256
`25e854bb35a12d6ad0aad4e8f2b638eee55ce8c1d664a1b449ee64694705d687`.
Do not open TEST/CONFIRMATION. If any frozen floor fails, record `NO_PASS` and do
not retune against VALIDATION; return to DEVELOPMENT with a new candidate lineage.
