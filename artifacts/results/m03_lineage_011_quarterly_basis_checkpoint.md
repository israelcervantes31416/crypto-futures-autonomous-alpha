# M03 checkpoint — Lineage-011 delivery basis closed

Status: `DEVELOPMENT_FAIL_LINEAGE_CLOSED`

## Decision and opinion

The fully funded BTC COIN-M quarterly basis rule made money but is not a viable
candidate under its frozen contract. Baseline earned $14,766, or 3.34% annualized
on fixed $100,000, below the 6% floor. Only 6/18 contracts entered, only two of
2021–2024 contributed positive PnL, the largest winning contract supplied 34.6%
of positive PnL, and one contract was invalidated by a spot archive interruption.
The strongest operational rejection is capacity: the minimum conservative
scalable capital was only $6,631 and the $100,000 reference fill failed the 1%
prior-hour participation rule.

The adverse profile earned more than baseline because its six-hour transfer
delay happened to improve realized entries. That stress is not monotonic and
must not be interpreted as evidence that worse execution helps. The baseline,
zero-cost algebra, 24-hour delays, exact ledger and conservative maintenance
marks remain useful diagnostics; none can waive the failed floors.

## Evidence and provenance

- pre-price contract commit: `e79d73e`;
- contract SHA-256: `29109c08f682c8edaf7466a7ed0be6cc0eeca714f2be6351b3ab14b3dc7e33dd`;
- 108 official monthly ZIP checksums verified, 19 external artifacts;
- external data manifest SHA-256: `aae360745b0a16362da9168a06bdfaf33305afae8023e46f13d924b1947f3511`;
- external result SHA-256: `6cb1ea8ae3f88f603694efc67ec136bea9a5feb2bb633ac60fceac0395dba953`;
- external ledger SHA-256: `2d6362d30981b87d9e65817f15692aef19e0c43de31cadefc2eb1971a728ef16`;
- ETH acquired: false; observations at or after 2025-01-01 acquired: false.

## Criticism, opportunities and hidden risk

Quarterly basis is episodic rather than a continuously scalable engine. A TWAP
could improve the artificial single-hour capacity bound, but at the observed
minimum it would require roughly two orders of magnitude more liquidity to meet
the frozen $500,000 floor. Lowering the basis threshold after observing these
contracts would be retrospective rescue. Venue default, ADL, transfer suspension
and settlement changes remain outside kline evidence.

The durable opportunity is the exact inverse accounting and verified delivery
archive support, not this candidate. Reuse the infrastructure only for a new,
predeclared mechanism. Do not acquire the ETH holdout or 2025+ to rescue it.

## Autonomous actions and next priority

Codex predeclared before price acquisition, built checksum-gated acquisition,
implemented causal inverse accounting and fixtures, evaluated once, disclosed
every failed floor and closed the family. The next priority is a structurally
different, liquid non-carry hypothesis with a new future temporal holdout.

`independent_cross_agent_reproduction = PENDING`
