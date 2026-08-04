"""Persistent prospective runtime for the standing crypto-futures candidate.

MISSION-07 Track A. The research side of this project has produced everything a
backtest can produce and the binding constraint is now evidence that only forward
time can supply. This package operates the candidate continuously against real
post-seal market data, simulates the full order lifecycle with the same execution
model the backtest uses, and records every intent, fill, cost and reconciliation to
a tamper-evident append-only ledger.

Three hard invariants are enforced in code rather than by convention:

  SEAL      no module may request market data dated before 2026-07-01. The guard
            raises; it is not a comment and not a default that can be overridden.
  NO ORDERS order submission is a single gate that is closed. Every intent is
            produced, priced, logged and reconciled, and nothing is ever sent.
  SECRETS   credentials are read into memory from the authorised external file and
            never enter a log line, artifact, ledger entry, exception or stdout.
"""

from __future__ import annotations

SEAL_END_EXCLUSIVE = "2026-07-01"
"""The 2026H1 evaluation scope is 2026-01-01..2026-07-01 exclusive and human
authorisation to release it was declined on 2026-08-02. Nothing at or after this
date is sealed; nothing before it may be requested."""

ORDER_SUBMISSION_ENABLED = False
"""The single gate for sending anything to a venue. Closed. Flipping it is a human
decision, and every code path that would submit checks it and refuses."""

__all__ = ["SEAL_END_EXCLUSIVE", "ORDER_SUBMISSION_ENABLED"]
