# M03 lineage-002 SELECTION checkpoint

Status: `NO_PASS_LINEAGE_CLOSED_DEVELOPMENT_CONTINUES`

## Evidence

The single authorized B10 VALIDATION opening ran once under freeze `87622f1331eba9b174a60185d7eefe4f309a81bc671ad1783ca038ab62fcbd52`. Thirty-five validation artifacts were checksum-verified and opened. The source interval was 2025-12-08 through 2026-03-31; December was causal warmup with no trading or PnL, and economic SELECTION contained 90 days from 2026-01-01 through 2026-03-31.

Candidate `MH-20a93f149431` returned -$777.79 net on $100,000 reference capital, -3.16% annualized return, -0.238 daily Sharpe, 0.963 daily profit factor, and 8.06% maximum drawdown. One of two chronological halves and two of three months were positive. Adverse costs returned -$995.56. Capacity breaches were zero.

Nine frozen floors failed: net PnL, annualized return, Sharpe, profit factor, both halves, leave-best-month, leave-best-symbol, symbol concentration, and adverse-cost PnL. Only drawdown, positive-month fraction, capacity, and unauthorized-file controls passed. Generated Windows worktree bytes SHA: `4c67be8dcbfcbc297e0997be9234a604fa27e1f4fafdf5ebc592aa6e753fe23a`; Git-normalized LF content SHA: `619a90ed6305855d18e53eb64361dd545ad327aacad57ceb5f157d83e180f652`. The distinction is line-ending normalization only; the parsed economic result is identical.

B10 VALIDATION is now consumed and prohibited for DEVELOPMENT or retuning. B10 TEST and CONFIRMATION remain `SEALED_UNOPENED`. No CONFIRMATION authority is requested. `independent_cross_agent_reproduction = PENDING`.

## Opinion

The candidate failed economically, not because of an overly strict secondary floor. Net expectation, risk-adjusted return, profit factor, both-half stability, concentration geometry, and adverse costs all rejected it. The six-year TRAIN result was a regime-dependent false positive or a multiple-testing survivor. The entire correlated quality-trend family should be closed; trying two-leg, breakout, path-efficiency, or regime-filter variants after seeing this holdout would be post-hoc rescue.

The engine and temporal contract behaved correctly. The failure therefore increases confidence in the evaluation process while reducing confidence in medium-term cross-sectional crypto trend as a standalone production alpha.

## Risks and opportunities

The project has now consumed two Binance holdouts without a passing system. Continuing to mine the same OHLCV/funding/flow panel has poor expected value and increases data-snooping risk. B10 TEST must not become a third development set.

The best next opportunity is a distinct economic mechanism and independent data lineage. Cross-venue funding/basis dispersion has a clearer structural source of PnL than another price-ranking variant and can be developed from public non-Binance data while reserving a new temporal or venue holdout. Operational complexity is higher, so it should be falsified cheaply before any execution shell is built.

## Autonomous actions

- Preserved the authorized result and all source/cache/context hashes.
- Closed lineage-002 and its correlated quality-trend variants without waiver or retuning.
- Prohibited B10 VALIDATION from future DEVELOPMENT use.
- Kept B10 TEST/CONFIRMATION sealed.
- Chose to pivot away from repeated price-trend mining toward a structurally different cross-venue mechanism and clean data lineage.

## Next priority

Create a small, manifest-driven public-data acquisition and research contract for cross-venue perpetual funding/basis dispersion. Use non-Binance DEVELOPMENT data and predeclare a clean venue/time holdout before inspecting performance. Stop the line quickly if funding differentials do not survive fees, hedge costs, execution latency, capacity, and venue risk.
