"""CLI for the prospective runtime. One tick, a status read, or a chain verification.

  python tools/claude_runtime_tick.py --status
  python tools/claude_runtime_tick.py --verify
  python tools/claude_runtime_tick.py                 # one idempotent tick
  python tools/claude_runtime_tick.py --as-of 2026-08-03

Safe to run repeatedly and safe to interrupt. Nothing is ever sent to a venue.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from runtime import ledger, supervisor  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", default=None, help="UTC date to run the tick as of")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--verify", action="store_true", help="verify the ledger chain and exit")
    ap.add_argument("--out", default=None, help="write the tick report to this path")
    args = ap.parse_args()

    if args.verify:
        print(json.dumps(ledger.verify(), indent=2))
        return
    if args.status:
        print(json.dumps(supervisor.status(), indent=2))
        return

    as_of = date.fromisoformat(args.as_of) if args.as_of else None
    try:
        report = supervisor.tick(as_of=as_of)
    except ledger.Halted as exc:
        print(f"HALTED: {exc}")
        raise SystemExit(2)

    if args.out:
        # Traces belong in the ledger, not duplicated into a second artifact.
        trimmed = {**report,
                   "settlements": {k: {kk: vv for kk, vv in v.items() if kk != "trace"}
                                   for k, v in report["settlements"].items()}}
        Path(args.out).write_text(json.dumps(trimmed, indent=2, sort_keys=True, default=str),
                                  encoding="utf-8")
        print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
