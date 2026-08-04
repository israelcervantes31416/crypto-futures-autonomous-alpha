# M05 checkpoint — SELECTION 2025 authority and provenance correction

## Human authority correction

The user did not run or close Lineage-007 SELECTION 2025. The sentence “La
SELECTION congelada ya está cerrada” in the MISSION-05 activation prompt was
generated incorrectly by ChatGPT and was not a real user action, decision or
authorization. D-013 propagated that attribution and is now explicitly
`SUPERSEDED` by D-015 rather than silently removed.

## Non-opening audit

The audit used only Git history/status, repository filenames, manifests, indexes,
hashes and focal contract reads. It did not open NPZ arrays or acquire any data.

- The repository contains the Lineage-007 freeze, DEVELOPMENT/robustness results
  and frozen evaluator, but no acquisition/opening runner, 2025 result, consumed
  manifest or authorization record for this SELECTION.
- The only post-freeze Git change before this correction was the MISSION-05 wiki
  integration; no economic evaluation artifact was added.
- No remote branch contains a Lineage-007 2025 result, consumption manifest or
  selection checkpoint after a fresh `git fetch --prune`.
- The project external store contained 62 files and no path matching 2025,
  selection, consumption or authorization.
- The exact frozen scope requires Binance spot 1d, COIN-M 1d and COIN-M funding
  for BTC/ETH/XRP. A filename-only audit across `C:\Users\israe\TradingData`
  found zero 2025 files matching those COIN-M contract symbols or Binance spot
  scope.
- Unrelated Binance USDM 2025 files exist under the legacy
  `TradingData\repository-local` store. They use a different market/contract and
  are not evidence that the frozen Lineage-007 split was acquired or opened.
- Canonical DEVELOPMENT manifests are checksum-identical to the freeze inputs:
  repaired static `e1c278a559dfbe9769af988dcec20ebaebbcbfd90927ad35439ddb315760345f`
  and public funding `d598009aa0a060865be7d0b9a31b01a9e1888ab87051dc9ae0cdf25a75b83a6b`.
  Their upper bound is `2025-01-01` exclusive and both declare
  `sealed_holdout_acquired=false`.

## Corrected state

`SEALED_UNACQUIRED_AWAITING_AUTHORIZATION`.

Freeze `M03-LINEAGE-007-SELECTION-2025` remains current and unchanged at SHA-256
`5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433`.
Candidate, code, weights, costs, floors, seeds and configuration remain frozen.
One opening requires new explicit human authorization. B24/B10 TEST,
CONFIRMATION, credentials, Demo, mainnet, capital, orders and persistent processes
remain outside authority.

Related: [[Selection 2025]], [[Splits and Gates]], [[Decisions]], [[log]].
