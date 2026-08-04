# M03 Lineage-021 — causal market-volatility overlay

Date frozen before economic replay: 2026-08-01

Status: `DEVELOPMENT_PASS_AWAITING_SELECTION_AUTHORIZATION`

Canonical DEVELOPMENT contract SHA-256:
`2abc5d7652f351cdd94f858119eef884e08759c5ef8a96ad36c4bf50d0d9ba28`

## Decision

Lineage-020 demonstrated that account netting and 16-slice execution make the
unchanged broad-momentum alpha economically positive at both $100k and $1m.
Baseline produced $56,451 (12.09% annual, Sharpe 1.00), 5/5 years and 13/20
positive quarters; adverse retained $53,477 and the gross inverse lost $64,737.
It still failed its frozen daily PF (1.185 < 1.20) and drawdown (16.97% > 10%)
floors. It is closed as a failed architecture, not amended.

A bounded TRAIN attribution found that the top causal market-volatility quartile
had PF 1.05, versus 1.44 in the lowest quartile. Five explicitly exploratory
diagnostics were observed (two strategy-vol targets and three market-vol
thresholds). This means Lineage-021 is selected on TRAIN and cannot claim clean
validation even if it passes DEVELOPMENT.

## Frozen risk mechanism

- The alpha, 7/14-day horizons, four legs per side, 50% risk-on gross, universe,
  liquidity sizing, costs, funding, account netting, 16-slice execution and
  fail-closed gap policy are unchanged from Lineage-020.
- For each market day, calculate the cross-sectional median log return using
  symbols in the point-in-time universe with finite consecutive closes.
- Before day `t` orders, calculate sample standard deviation of the 28 market
  returns ending at `t-1`, annualized by `sqrt(365.25)`. Nothing from day `t`
  enters the state.
- If volatility is above 60%, multiply the entire unscaled active-vintage target
  by 0.25; otherwise multiply by 1.00. The account executes only the net delta.
  The low nonzero state avoids discontinuous liquidation and keeps measurement
  of the alpha live during stress.

## Falsification and gate

The eight scenarios and every economic floor are identical to Lineage-020,
including direct $1m baseline/adverse replays, daily PF 1.20 and drawdown 10%.
There is no grid or fallback rule inside this replay. A failure closes this exact
overlay; floors will not be changed.

If every floor passes, the only defensible next step is a frozen evaluation on a
new, explicitly authorized Binance 2026 SELECTION. No 2026 data has been acquired
or opened. B24/B10 2025, TEST and CONFIRMATION remain prohibited.

`independent_cross_agent_reproduction = PENDING`.
