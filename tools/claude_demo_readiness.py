"""Is the bot actually ready to trade Demo, and what exactly is stopping it?

Claiming "operational except for one flag" is worthless unless it is checked, so this
constructs a real book against the venue's real filters, runs every guard that would run
before submission, and reports what would go on the wire and what the venue would refuse.
It does not submit.

Two sizes are checked, because size is the binding constraint and not the flag:

  the specified capital   $100,000, which is what every candidate was developed at
  the actual Demo balance whatever the account currently holds

Read-only GET against Binance Demo for the filters and account state. No orders.
"""

from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import claude_l021_independent_replay as rep  # noqa: E402
from runtime import ORDER_SUBMISSION_ENABLED, ledger, marketdata, orders, policy, venue  # noqa: E402

OUT = REPO / "artifacts" / "results" / "m03_demo_readiness.json"
N_SLICES = rep.N_SLICES
LEGS = rep.LEGS_PER_SIDE


def book_at(capital: float, gross: float, hold_divisor: int, longs, shorts, prices):
    """The target notional per symbol a candidate would ask for at this capital."""
    per_leg = capital * gross / (hold_divisor * LEGS * 2)
    out = {}
    for s in longs:
        if s in prices:
            out[s] = per_leg
    for s in shorts:
        if s in prices:
            out[s] = -per_leg
    return out, per_leg


def main() -> None:
    client = venue.DemoReadOnlyClient()
    raw = client.filters(policy.PANEL_UNIVERSE)
    filters = dict(raw)
    account = client.account_summary()
    positions = client.open_positions()
    balance = account["total_wallet_balance"]
    print(f"Demo account: balance ${balance:,.2f}  canTrade={account['can_trade']}  "
          f"open positions {len(positions)}")
    print(f"filters for {len(filters)} of {len(policy.PANEL_UNIVERSE)} panel symbols")

    end = date.today() - timedelta(days=1)
    panel = marketdata.build_panel(policy.PANEL_UNIVERSE, marketdata.SEAL_FLOOR + timedelta(days=2), end)
    syms = [str(s) for s in panel["symbols"]]
    close = panel["close"]
    prices = {}
    for j, s in enumerate(syms):
        col = close[:, j]
        col = col[np.isfinite(col)]
        if col.size:
            prices[s] = float(col[-1])

    # A representative book. The candidate is not live-eligible yet, so the legs are the most
    # liquid names of the frozen panel rather than a live signal -- declared, not disguised.
    liq = np.nanmedian(panel["quote_volume"][-20:], axis=0)
    order = [syms[i] for i in np.argsort(np.where(np.isfinite(liq), liq, -np.inf))[::-1]
             if syms[i] in prices]
    longs, shorts = order[:LEGS], order[LEGS:2 * LEGS]
    print(f"representative book: long {longs}  short {shorts}")

    cand = policy.BY_NAME["L028_STATE_HOLD"]
    report = {}
    for label, capital in (("specified_100k", 100_000.0), ("actual_demo_balance", balance)):
        notional, per_leg = book_at(capital, cand.gross_fraction, cand.hold_budget_divisor,
                                    longs, shorts, prices)
        children = orders.build_children(cand.name, "READINESS-CHECK", notional, prices,
                                         filters, capital, N_SLICES)
        submitter = orders.Submitter(ledger.Guard(capital), filters)
        pre = submitter.preflight(children, {k: abs(v) for k, v in notional.items()})
        exits = orders.build_exit(cand.name, "READINESS-CHECK",
                                  {s: notional[s] / prices[s] for s in notional}, prices,
                                  filters, capital)
        sample = next((c for c in children if c.submittable), None)
        report[label] = {
            "capital": capital, "target_leg_notional": per_leg,
            "child_notional": per_leg / N_SLICES,
            "children_constructed": len(children),
            "preflight": pre,
            "exit_orders_constructed": len(exits),
            "exit_orders_submittable": sum(1 for c in exits if c.submittable),
            "example_wire_params": sample.to_params() if sample else None,
        }
        print(f"\n{label}: leg ${per_leg:,.2f}  child ${per_leg/N_SLICES:,.2f}")
        print(f"  children {len(children)}  submittable {pre['submittable']}  "
              f"rejected {pre['rejected']}  reasons {pre['reject_reasons']}")
        print(f"  exits {len(exits)} constructed, {report[label]['exit_orders_submittable']} submittable")
        if sample:
            print(f"  example wire params: {sample.to_params()}")

    # Does anything actually stop this, and is it the flag?
    blockers = []
    if not account["can_trade"]:
        blockers.append({"blocker": "venue", "detail": "the Demo account reports canTrade false, "
                                                      "so the venue itself would reject orders",
                         "under_my_control": False})
    small = report["actual_demo_balance"]["preflight"]["submittable"] == 0
    if small:
        blockers.append({"blocker": "size",
                         "detail": f"at the account balance of ${balance:,.2f} not one child order "
                                   f"clears the venue's minimum size filters. Full 16-slice routing "
                                   f"needs about $80,000.",
                         "under_my_control": False})
    if not ORDER_SUBMISSION_ENABLED:
        blockers.append({"blocker": "gate",
                         "detail": "ORDER_SUBMISSION_ENABLED is False. Opening it is a human "
                                   "decision and I will not open it.",
                         "under_my_control": False})

    payload = {
        "question": "is the order path complete, and what exactly blocks real Demo fills",
        "demo_account": account,
        "open_positions_on_venue": positions,
        "representative_book": {"long": longs, "short": shorts,
                                "note": "the champion is not live-eligible yet, so these are the "
                                        "most liquid frozen-panel names rather than a live signal. "
                                        "Declared, because a readiness check that pretended to be a "
                                        "live decision would be worse than useless."},
        "candidate": {"name": cand.name, "gross_fraction": cand.gross_fraction,
                      "hold_budget_divisor": cand.hold_budget_divisor,
                      "warmup_days": cand.warmup_days},
        "by_capital": report,
        "blockers": blockers,
        "what_is_complete": [
            "deterministic client order ids, so a retry after a timeout cannot double-fill",
            "construction and quantisation against the venue's real tick, step, minQty and "
            "minNotional filters, with rejection rather than silent shrinkage",
            "exposure and kill-switch guards running before anything would be sent",
            "reduceOnly exit construction that flattens open positions",
            "three-way fill reconciliation: intended against summed fills against venue position, "
            "with drift surfaced as a halt condition",
            "restart recovery from the append-only ledger rather than from memory",
        ],
        "what_demo_fills_would_and_would_not_prove": (
            "they would validate the data path, order construction, fill handling, cost model and "
            "reconciliation. They would NOT demonstrate profitability: testnet runs its own order "
            "book with synthetic liquidity and prices that drift from mainnet, which is why "
            "MISSION-06 section 7 states Demo exists to learn whether engineering preserves or "
            "destroys an estimated edge rather than to establish one."),
        "orders_sent": 0, "mainnet_reached": False, "real_capital_used": 0,
        "credentials": venue.redacted_status(),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print("\nblockers:")
    for b in blockers:
        print(f"  [{b['blocker']}] {b['detail']}")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
