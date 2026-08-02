# M03 Lineage-019 — Binance broad-momentum capacity replication

Date frozen before current replay: 2026-08-01

Status: `DEVELOPMENT_TARGET_VENUE_REPLICATION_PREDECLARED`

Canonical DEVELOPMENT contract SHA-256:
`0d1fa8da6a3dce9d90100046dda91e56a33d4b3cef39ec7e9f4fc3997a4a7120`

## Decision

Lineage-018 passed every frozen economic, temporal, cost, margin and negative
control but failed the $1 million Bybit capacity floor. Its hourly result was
+$33,879, 8.61% annual, Sharpe 1.27, PF 1.73, 5.28% drawdown and 4/4 positive
years; adverse and one-day delay survived, while exact reversal lost. Maximum
realized participation was 1.44%, limiting scale to about $139k.

That is a venue-liquidity failure, not permission to waive the floor. Lineage-019
keeps candidate `MH-a8b70571daec` byte-for-byte identical and asks whether the
target Binance venue supports the same economics at useful scale. No parameter,
weight, horizon, symbol-count or cost changes after Lineage-018. Count floors are
scaled upward for Binance's five-year sample; economic and risk floors are
unchanged.

## Frozen replay

- Exact B24 TRAIN daily cache only, SHA-256
  `f4df986f0cbe971fe957f884f96631af7330c5b266361fb995d1f6357e127e22`.
  It derives actual 00:30 UTC opens/volumes from checksummed 15-minute Binance
  archives and contains no 2025+ economic rows.
- Daily overlapping cohorts; seven-day cross-sectional return; long four winners
  and short four losers; hold 14 days; total intended gross 50%; fixed $100,000
  capital; no compounding.
- Existing point-in-time membership, 20-bar causal 10th-percentile execution
  liquidity sizing and 2% hard realized-participation cap remain unchanged.
- Baseline and adverse costs are exactly the Lineage-018 profiles. Funding event
  ordering is the cache's verified before-exit/after-entry convention.

## Immutable floors

All must pass: positive baseline/adverse PnL; 5%/3% annualized return; daily
Sharpe 0.80, PF 1.20, drawdown 10%; both halves, at least 4/5 years and 12/20
quarters positive; at least 1,500 campaigns; leave-best-year/symbol positive;
maximum positive-symbol share 40%; zero-funding retention 70%; gross reversal
negative; one-day delayed adverse both halves positive; zero capacity breaches,
at least $1 million scalable capital, half-volume survival; adverse margin buffer
10x; and ledger reconciliation below $0.01.

This cache participated in earlier broad DEVELOPMENT research, so this replay is
not advertised as a clean holdout. Its purpose is target-venue replication and
capacity falsification of a candidate selected on Bybit. Passing freezes the
candidate and stops before Binance 2026, which remains `SEALED_UNACQUIRED` and
requires explicit human SELECTION authorization. B24/B10 2025, TEST and
CONFIRMATION remain prohibited.

`independent_cross_agent_reproduction = PENDING`.
