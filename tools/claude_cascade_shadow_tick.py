"""Run one prospective tick of the Lineage-042 cascade shadow sleeve.

Read-only and order-free by construction. It detects cascade events on post-seal 15-minute
data the shadow runtime already caches, commits every decision -- taken or FLAT -- to the
hash-chained ledger before the outcome is knowable, and settles the ones whose two-hour
horizon has completed.

    python tools/claude_cascade_shadow_tick.py
    python tools/claude_cascade_shadow_tick.py --status
    python tools/claude_cascade_shadow_tick.py --as-of 2026-08-03

This is the step Lineage-042's contract named: the lineage passed eight of nine clauses and
failed the ninth because 84 trades cannot pay for a 289-strategy search. Only forward
evidence can settle that, and only if it is recorded before the answer is known.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from runtime import cascade_sleeve, ledger, marketdata  # noqa: E402


def status() -> dict:
    """What the ledger already holds for this sleeve. No network, no writes."""
    decisions, settlements = [], []
    for record in ledger._lines():
        if record.get("kind") == "CASCADE_DECISION":
            decisions.append(record["payload"])
        elif record.get("kind") == "CASCADE_SETTLEMENT":
            settlements.append(record["payload"])
    net = sum(float(s.get("net_pnl", 0.0)) for s in settlements)
    reasons: dict[str, int] = {}
    for s in settlements:
        key = str(s.get("exit_reason"))
        reasons[key] = reasons.get(key, 0) + 1
    wins = [s for s in settlements if float(s.get("net_pnl", 0.0)) > 0]
    return {
        "chain": ledger.verify(),
        "decisions_logged": len(decisions),
        "decisions_taken": sum(1 for d in decisions if d.get("taken")),
        "decisions_flat": sum(1 for d in decisions if not d.get("taken")),
        "settlements": len(settlements),
        "settled_net_pnl": net,
        "settled_win_rate": (len(wins) / len(settlements)) if settlements else None,
        "exit_reasons": reasons,
        "gate_threshold_frozen_train_q80": cascade_sleeve.GATE_THRESHOLD_TRAIN_Q80,
        "evidence_class": "PROSPECTIVE_SHADOW_NO_ORDERS_NO_CAPITAL",
        "honest_reading": (
            "settled shadow PnL is not proof of alpha and is far too short to be. What it "
            "does settle, and what TRAIN never can, is whether the events fire at the rate "
            "the backtest implies, whether the dislocation distribution matches, and whether "
            "the realised outcome belongs to the backtest's distribution."),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--status", action="store_true",
                        help="report what the ledger holds and exit without writing")
    parser.add_argument("--as-of", type=str, default=None,
                        help="ISO date of the last complete day to consider")
    args = parser.parse_args()

    if args.status:
        print(json.dumps(status(), indent=2, sort_keys=True, default=float))
        return

    as_of = (datetime.fromisoformat(args.as_of).date() if args.as_of
             else date.today() - timedelta(days=1))
    marketdata.guard(as_of)
    result = cascade_sleeve.tick(as_of=as_of)
    print(json.dumps({k: v for k, v in result.items()
                      if k not in ("committed", "settlements")},
                     indent=2, sort_keys=True, default=float))


if __name__ == "__main__":
    main()
