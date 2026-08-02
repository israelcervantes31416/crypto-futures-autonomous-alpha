# M03 Lineage-007 — causal funding-carry hysteresis

## Lineage boundary

Lineage-006 remains immutable `NO_PASS` because 2022 was negative. Lineage-007 is
a new DEVELOPMENT design motivated by the economic diagnosis: unconditional
exposure pays transition cost and accepts negative carry even when the trailing
funding regime does not cover a round trip. It does not alter or overwrite any
Lineage-006 result.

Use only open Binance 2021–2024 data already checksummed. Binance 2025 remains
unacquired and is reserved as a possible clean SELECTION requiring explicit human
authorization after a freeze.

## Fixed causal rule before results

- Same BTCUSD/ETHUSD/XRPUSD inverse-coin sleeves; no symbol selection or capital
  redistribution. Each sleeve is `$100,000 / 3` when active and cash when flat.
- At UTC day open, compute that symbol's sum of funding over the preceding 28
  complete UTC days. The current day's events are unavailable to the signal.
- Enter when trailing funding is strictly above 72 bps: twice the declared 36 bps
  round-trip transition friction.
- Once active, exit when trailing funding is at or below 36 bps. This hysteresis
  has an economic cost interpretation and is not grid-searched.
- No signal exists until 28 complete historical days are available.
- Entry occurs at daily spot/inverse open. The near-midnight funding event is not
  earned on an entry day; later events are. Exit occurs at open and earns no
  funding or mark move for that day. Final positions are forcibly closed.
- Each episode re-establishes coin collateral and matching inverse notional from
  that day's two opens. Funding cash is swept at 25 bps baseline / 50 bps adverse.
- Transition friction remains 18 bps on each entry and each exit, 25 bps adverse.

## Predeclared DEVELOPMENT floors

Require baseline and adverse net PnL positive, both chronological halves positive,
at least 3/4 positive calendar years, leave-best-symbol and leave-best-month PnL
positive, maximum positive symbol share ≤60%, and inverted-funding PnL negative.
Require at least 365 active days per symbol, at least 1,095 total active
symbol-days, and structural margin survival through the unchanged 2% core grid.

The already-passed unconditional Binance capacity screen is conservative for any
transition day because its worst-day participation floors passed. Exact tier
history, ADL and operational exits remain later qualification work.

A DEVELOPMENT pass permits a deterministic freeze proposal only. It does not
open 2025, TEST, CONFIRMATION, Demo, credentials, orders or capital.
