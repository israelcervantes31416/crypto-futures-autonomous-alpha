# M02 lineage-002 DEVELOPMENT checkpoint

Status: `AWAITING_B10_SELECTION_AUTHORIZATION`

## Prior frozen SELECTION

The single authorized B24 VALIDATION opening was consumed exactly once under freeze `25e854bb35a12d6ad0aad4e8f2b638eee55ce8c1d664a1b449ee64694705d687`. `M02-MH-PORTFOLIO-001` returned `NO_PASS`: net return was 4.479%, annualized return 4.482%, and daily Sharpe 0.555, below the predeclared 5%, 5%, and 0.70 floors. The whole portfolio is closed without component cherry-picking or retrospective waiver. B24 VALIDATION is prohibited from further DEVELOPMENT; B24 TEST and CONFIRMATION remain sealed.

## New DEVELOPMENT evidence

`M02-LINEAGE-002-IDIO-TREND` uses one causal, market-beta-adjusted cross-sectional trend rule: 14-day lookback, 14-day overlapping holds, four longs and four shorts, 50% gross exposure, no leverage. The DEVELOPMENT cache contains only B24 TRAIN plus B10 TRAIN: 2,168 contiguous days, 61 symbols, 2020-01-01 through 2025-12-07.

Frozen candidate `MH-20a93f149431` produced $96,131.33 net on $100,000 fixed reference capital across six years, 16.20% annualized fixed-capital return, 12.02% fixed-capital-equivalent CAGR, 1.452 daily Sharpe, 1.296 daily profit factor, and 10.30% maximum drawdown. Both chronological halves, all six years, 18/24 quarters, and 45/72 months were positive. Leave-best-month and leave-best-symbol PnL remained above $83,000; maximum symbol contribution was 13.10%.

Adverse costs remained positive at $90,750.32 with zero capacity breaches. The common-symbol ablation remained positive at $82,330.92. Exact signal inversion lost $123,487.08 and had zero positive years. The candidate exceeded all 20 deterministic random-ranking controls; their mean was -$13,591.02 and best was $410.69. A 5,000-draw 14-day circular block bootstrap had $55,161.28 p05 net PnL. The report and 16,160-row ledger reproduced byte for byte.

## Opinion

The plausible edge is not raw crypto direction. It is persistence in asset-specific return after removing common market beta, combined with slow turnover and cross-sectional neutrality. The broad positive parameter surface, six positive years, common-symbol ablation, inverted loss, and random-control separation make this materially more credible than the failed three-sleeve portfolio. It is still only DEVELOPMENT evidence, not a profit claim.

## Critique of the approach

The 72-configuration family search creates multiple-testing exposure, and choosing four legs instead of the in-sample PnL-maximizing two legs still uses DEVELOPMENT judgment. Closely related quality-trend variants are redundant, so an ensemble would mostly disguise the same bet. B10 does not fully eliminate survivorship bias, and its future monthly universe metadata was visible in the routing manifest even though no sealed economic array was opened or used in design. The DEVELOPMENT drawdown of 10.30% is already slightly worse than the frozen 10% SELECTION floor; that floor is intentionally not relaxed.

## Areas of opportunity

If clean B10 VALIDATION passes, the highest-value next step is to preserve this simple rule and request CONFIRMATION authorization, not add features. If it fails, useful directions remain independent data lineages, point-in-time universe reconstruction, cross-venue validation, and explicit regime/crowding diagnostics in DEVELOPMENT. None should be selected using the consumed validation result.

## Hidden risks

The main risks are short-lived validation length, incomplete point-in-time universe history, delistings and emergency exits, crowding in medium-term cross-sectional momentum, regime dependence, and execution deterioration above the tested $500,000 ceiling. Independent cross-agent reproduction remains `PENDING`. No Binance Demo, order endpoint, credential, capital, persistent runtime, TEST, or CONFIRMATION was used.

## Concrete improvements

The engine now has fail-closed B10 split routing, checksum verification, causal daily derivation, exact negative controls, common-universe ablation, deterministic ledger output, scale tests, and a one-shot SELECTION runner. Generic DEVELOPMENT-grid metadata was corrected so combined caches are no longer mislabeled as B24. Large regenerable grids and ledgers remain local while compact manifests and decision evidence are versioned.

## Autonomous actions completed

- Closed the failed B24 portfolio without retuning or component rescue.
- Built a new TRAIN-only lineage rather than optimizing against B24 VALIDATION.
- Falsified four related quality-trend mechanisms over a bounded 72-configuration budget.
- Rejected a redundant ensemble and froze one lower-concentration candidate.
- Predeclared B10 VALIDATION floors, seeds, costs, code, data, candidate, and operational ceiling.
- Verified 30 economic fixtures plus 7 engine tests and exact report/ledger determinism.

## Freeze and next priority

Pre-SELECTION freeze: `artifacts/freezes/m02_lineage_002_preselection_freeze.json`

Freeze SHA-256: `a7f5be6b8fb9ca4e32f9dcf561e2cedbfa4d05e50f971529e2cb9e19c7da0782`

Next priority: obtain explicit authorization for one opening of B10 VALIDATION only, then run the frozen SELECTION exactly once. B10 TEST/CONFIRMATION is outside that request and remains sealed. No B10 VALIDATION output currently exists.
