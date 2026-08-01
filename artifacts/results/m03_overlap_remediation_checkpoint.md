# MISSION-03 activation and B10 overlap remediation

Status: `AWAITING_B10_SELECTION_AUTHORIZATION_CLEAN_2026Q1`

## Evidence

- MISSION-03 is the permanent active mission. Its rules are consolidated independently in `AGENTS.md`, `CLAUDE.md`, and external `PROJECT_STATE.md`.
- B24 VALIDATION remains consumed. The prior portfolio remains `NO_PASS`; B24 VALIDATION is prohibited from retuning and B24 TEST/CONFIRMATION remains sealed.
- Lineage `M02-LINEAGE-002-IDIO-TREND` and candidate `MH-20a93f149431` are unchanged. No parameter, weight, cost, floor, seed, DEVELOPMENT datum, or economic rule was tuned for this remediation.
- The superseded B10 freeze `a7f5be6b8fb9ca4e32f9dcf561e2cedbfa4d05e50f971529e2cb9e19c7da0782` must not be used: it began economic measurement on 2025-12-08, overlapping B24 VALIDATION already observed through 2025-12-31.
- New source partition contract: B10 VALIDATION 2025-12-08 through 2025-12-31 is causal signal warmup only, with all entry and PnL disabled. Clean economic SELECTION is 2026-01-01 through 2026-03-31: 90 days.
- The engine now accepts a frozen `trade_start_ms`. Scores, liquidity history, and point-in-time universe may use earlier causal context, but no campaign can enter before the clean economic boundary.
- A synthetic regression test proves that every ledger campaign begins on or after the boundary. Total verification is 30 economic fixtures plus 8 engine tests: 38/38 PASS.
- The modified engine reproduced the existing six-year DEVELOPMENT report and 16,160-row ledger byte for byte: report SHA `411c9ce131aeedef88c438bba1c077dcb66a9f37e34da37a5c46642ca6f42567`; ledger SHA `5a5c812e5c255144db2121a162fc8f9fc9cb9ccc56601ac670833ec60b957c5e`.
- B10 VALIDATION, TEST, and CONFIRMATION arrays remain sealed. No validation cache, context, or result exists.
- New freeze: `artifacts/freezes/m03_lineage_002_preselection_freeze.json`, SHA `8631abc544266a52f3995380927e035ee649784fe07eb5909275d82b602cd706`.
- `independent_cross_agent_reproduction = PENDING`.

## Opinion

The previous runner would have overstated holdout cleanliness even though the candidate itself was frozen before B10. Counting December PnL after observing that period in B24 is avoidable contamination. Using December only as historical context is economically causal at the January boundary and preserves almost all useful B10 information without pretending the overlap is unseen.

The idiosyncratic-trend candidate remains worth one clean SELECTION. Its broad DEVELOPMENT surface, temporal stability, common-universe ablation, exact inversion, random controls, adverse costs, and concentration geometry are substantially stronger than the failed B24 portfolio. It is still an unconfirmed backtest, not an operating profit claim.

## Critique, opportunities, and hidden risks

- The clean holdout is only 90 calendar days and roughly 76 possible entry days after respecting a 14-day exit horizon. Annualized return, drawdown, and two-half floors will therefore be noisy.
- The frozen 10% drawdown floor is slightly stricter than DEVELOPMENT's 10.30%; it is intentionally unchanged.
- B10 survivorship bias is not fully eliminated, future universe metadata was visible in the manifest, and medium-term cross-sectional momentum can crowd or reverse sharply.
- The current daily replay does not prove exchange connectivity, restart recovery, clock discipline, order reconciliation, kill switches, or shadow/Demo parity. Building those before a clean SELECTION would increase code surface around an unvalidated alpha; the higher-value sequence is SELECTION first, then the minimum operational shell.
- If SELECTION passes, the next priority is evidence preservation followed by explicit CONFIRMATION authorization. If it fails, the result must not tune this lineage; DEVELOPMENT should pivot to a new point-in-time universe, independent venue/data lineage, or prospectively accumulated holdout.

## Autonomous actions

- Replaced MISSION-02 as permanent authority in both agent routers and Obsidian.
- Rejected the previous freeze before it could be authorized.
- Chose a clean economic boundary rather than changing the candidate to make the shorter period easier.
- Added an engine-level entry embargo while retaining causal signal warmup.
- Added synthetic proof of zero pre-boundary entries and fail-closed freeze checks for authority, runtime, code, data, periods, floors, and partition counts.
- Reproduced all existing DEVELOPMENT evidence exactly and created a new M03 freeze.

## Next priority

Obtain explicit human authorization for exactly one opening of B10 VALIDATION under freeze `8631abc544266a52f3995380927e035ee649784fe07eb5909275d82b602cd706`. That authorization must not include B10 TEST, CONFIRMATION, credentials, Binance Demo, mainnet, capital, order endpoints, or persistent processes.

After authorization, preflight Git and freeze, then run `python -m alpha_engine.lineage_002_selection --root C:\Users\israe\TradingData\crypto-futures-quant-lab-data\track_b\b10 --authorization-record <exact_authorization_text> --expected-freeze-sha256 8631abc544266a52f3995380927e035ee649784fe07eb5909275d82b602cd706` exactly once.
