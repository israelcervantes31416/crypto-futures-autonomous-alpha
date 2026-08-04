# M03/M04 checkpoint — Lineage-007 frozen for 2025 SELECTION

## Decision

Treat unauthenticated public historical GETs as authorized DEVELOPMENT data, not
operational mainnet. This removed an artificial gate while preserving all sealed
splits. The compact rule is canonical in `AGENTS.md` and `CLAUDE.md`.

Lineage-006 remained immutable `NO_PASS` after Binance reproduction failed its
positive-year floor. Its mechanism was retained as a parent only because target
capacity and conservative inverse-liquidation screens passed. Lineage-007 added a
single causal, cost-derived hysteresis rule; it did not retune Lineage-006.

## Evidence

- Public Binance funding DEVELOPMENT manifest:
  `d598009aa0a060865be7d0b9a31b01a9e1888ab87051dc9ae0cdf25a75b83a6b`.
- Static/API exact overlap: 8,001 events; no imputation.
- Immutable Lineage-006 target result:
  `1ca77f0bc19ab8ebc5aac120c20236283a85cacaddba869abd1e8b688606a095`,
  `NO_PASS` on 2/3 positive years.
- Binance operability result:
  `d012b442a960a7dba724f9c14f16ae11752518eeb8afba86f9b8bcc836d5d1f2`,
  capacity/margin/liquidation `PASS`.
- Lineage-007 DEVELOPMENT result:
  `7310617854ffd01e2ca91ae7ab6d417544ac7d317a5eb9f90f4e670dba86bcaf`,
  +$33,888 net, 8.47% annualized, Sharpe 6.72, DD 1.19%, 3/4 years,
  both halves, adverse +$32,903, inverted -$38,630, basis-only -$2,272.
- Robustness result:
  `7794ad281534de15a2b1e58c0fc60ff80093a66d3e86cc96817570f7034efba1`,
  all six predeclared scenarios `PASS`; no variant selection.
- 66 tests, compileall and diff checks `PASS`.

## Freeze and gates

The unique candidate is frozen in
`artifacts/freezes/m03_lineage_007_selection_2025_freeze.json` under canonical
freeze SHA-256
`5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433`.

Binance 2025 remains `SEALED_UNACQUIRED`. B24/B10 TEST and CONFIRMATION remain
`SEALED_UNOPENED`; no credential, account/order endpoint, Demo, capital, shadow or
persistent process was used. `independent_cross_agent_reproduction = PENDING`.

## Opinion, criticism and next priority

The candidate is economically credible enough for one clean SELECTION, not for
operation. Funding is identified, target capacity is adequate and nearby causal
rules agree, but 2021 concentration, a slightly negative 2022, correlated sleeves,
ADL/tier history and real exit failures remain material risks.

The only valuable next action is human authorization or rejection of the frozen
2025 SELECTION. A pass stops before CONFIRMATION; a fail consumes 2025 and closes
the candidate without retuning.
