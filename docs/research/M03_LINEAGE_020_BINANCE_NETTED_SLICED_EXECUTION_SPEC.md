# M03 Lineage-020 — Binance netted and sliced momentum execution

Date frozen before economic replay: 2026-08-01

Status: `DEVELOPMENT_OPERATIONAL_ARCHITECTURE_PREDECLARED`

Canonical DEVELOPMENT contract SHA-256:
`9c713254b22664b24ecf2f50ddee897470550e1834364fe4cd132dca78f11274`

## Decision

Lineage-019 replicated the unchanged Bybit-selected momentum candidate on
Binance TRAIN. It remained positive in baseline, adverse, both halves, 5/5
years, leave-best-year/symbol, zero-funding and one-day-delay controls. It
nevertheless failed promotion: 11/20 quarters, 17.64% drawdown and only $100k
of measured single-bar capacity.

The previous simulator also charged independent entry and exit orders to every
overlapping vintage even when those orders cancel inside one futures account.
That is a conservative research representation, but not the intended operating
system. A real account first nets the expiring vintage against the new target
and executes only the residual delta. Lineage-020 changes that execution
architecture without changing signal, ranking, horizons, legs, gross, universe,
funding, costs or frozen economic floors. This is a new lineage selected after
observing Lineage-019; it is not a retrospective amendment to Lineage-019.

## Frozen replay

- B24 TRAIN only, through 2024-12-31. The dedicated execution cache SHA-256 is
  `22f8733840ec9e510451ee7654b9810366243a432f433198d9e9abc24e1e5350`;
  its 40 manifest-declared TRAIN panels were checksum-verified. No sealed file
  was resolved or opened.
- Candidate remains exactly `MH-a8b70571daec`: seven-day cross-sectional
  momentum; four long and four short legs; daily vintages held 14 days; total
  intended gross 50%; no compounding.
- Each new vintage uses one common leg notional, bounded by 0.25% of the causal
  trailing 20-window 10th-percentile execution liquidity. Quantity is fixed at
  the first 00:30 UTC slice open until vintage expiry.
- Expiring and new intended quantities are netted at account level. Only the
  residual delta is submitted over 16 consecutive 15-minute opens from 00:30
  through 04:15 UTC. Each slice requests remaining quantity divided by remaining
  slices, carries unfilled quantity forward and cancels any final remainder.
  Realized participation is hard-capped at 2% per bar.
- Funding is applied on the position actually live at every event. Price PnL is
  marked exactly from prior close through intraday fills to current close; every
  fee and adverse fill price enters account PnL and the external ledger.

## Fail-closed amendment before successful replay

The first engine invocation aborted before calculating metrics or writing a
result/ledger because an official TRAIN discontinuity reached a live position.
The original contract had not declared the response. The aborted invocation
therefore supplied no economic observation and is preserved in the amended
contract rather than hidden.

For any live or desired symbol lacking a finite current/prior close, the engine
now cancels that symbol from all active intended vintages and flattens the actual
position at the last causally finite close with an additional 10% adverse price
penalty, scenario taker spread/slippage and fee. No unknown-interval funding is
credited. Re-entry requires ordinary causal signal and data eligibility to
recover. This is deliberately harsher than forward-fill and matches the prior
B24 emergency-exit principle. The replacement contract supersedes the aborted
contract SHA `de143b5a…`. The amended canonical contract is `9c713254…`.

## Immutable falsification

The original 5%/3% annual-return, 0.80 daily Sharpe, 1.20 profit-factor, 10%
drawdown, breadth, stability, inversion, funding, delay, margin and
reconciliation floors remain. Profit factor is now explicitly account daily
profit factor because netted orders cannot be honestly assigned back to
independent overlapping campaigns. Density requires at least 1,500 causal
daily vintage decisions.

Capacity is not inferred by linear extrapolation. The identical system is
replayed at $1,000,000 reference capital with all liquidity bounds and the 2%
per-slice cap active; it must still earn at least 5% baseline and 3% adverse
annualized with zero capacity breaches. Half-volume survival is also required.
Baseline/adverse at $100k, zero funding, gross inversion, one-day delayed signal,
half volume and both $1m scenarios were declared before economic execution.

Passing all floors freezes Lineage-020 and stops before Binance 2026, which is
`SEALED_UNACQUIRED` and requires explicit human authorization. B24/B10 2025,
TEST and CONFIRMATION remain prohibited.

`independent_cross_agent_reproduction = PENDING`.
