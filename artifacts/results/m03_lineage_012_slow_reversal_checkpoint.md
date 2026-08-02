# M03 checkpoint — Lineage-012 slow reversal closed

Status: `DEVELOPMENT_FAIL_CLOSED_DATA_INVALID`

## Decision and evidence

The frozen cross-sectional reversal replay stopped on 2022-02-25 because
`FILUSDT`, `FTMUSDT`, `LUNAUSDT`, `NEARUSDT`, `SOLUSDT` and `SUSHIUSDT` had live
quantities but no next executable open in the cache. The contract explicitly
required missing live execution data to fail closed. Codex did not use a future
price, last observation, survivor filter or retrospective emergency exit.

No return, Sharpe or other performance floor is claimed because economic
evaluation aborted at the integrity gate. The versioned summary points to the
external result SHA `20579c797bbb2626627e3015e43f51d401bc86a128070b5dceac8c7b82d5312a`.
Calendar 2026, TEST and CONFIRMATION were not acquired or opened.

## Opinion, criticism and opportunity

This failure is economically relevant: long-horizon altcoin portfolios require
an ex-ante delisting and emergency-exit contract, not merely a point-in-time
entry universe. Adding one after seeing the missing symbols would rescue the
same family retrospectively, so Lineage-012 is closed. Its arithmetic fixtures
remain reusable, but its hypothesis has no valid DEVELOPMENT result.

Future cross-sectional systems must acquire execution-complete delisting data or
freeze liquidation rules before observing PnL. A fixed highly liquid universe or
same-asset relative-value mechanism avoids much of this uncontrolled surface.

## Autonomous actions and next priority

Codex froze the candidate before replay, implemented fixed-quantity cohorts,
causal funding, costs, capacity, inversion and delayed controls, converted the
first missing-live-price exception into a deterministic fail-closed artifact,
and closed the lineage without opening its holdout. The next priority is a
same-asset or fixed-core relative-value mechanism with simpler operational exits.

`independent_cross_agent_reproduction = PENDING`
