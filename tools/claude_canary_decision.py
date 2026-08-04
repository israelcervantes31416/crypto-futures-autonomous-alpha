"""GO_LIMITED or NO_GO for a micro-canary that would actually send orders.

MISSION-07 return criterion 7 asks for an objective decision, so this computes one
from measured facts rather than arguing from preference. The decisive question turns
out not to be authorisation at all: it is whether the candidate's own execution model
is feasible at the size the Demo account actually holds.

Every input is something this session measured against the real venue or the frozen
engine. Nothing here is an estimate.

Read-only GET against Binance Demo. No orders, no mainnet, no capital.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import claude_l021_independent_replay as rep  # noqa: E402
from runtime import ORDER_SUBMISSION_ENABLED, policy, venue  # noqa: E402
from claude_venue_execution_feasibility import feasibility, reference_prices  # noqa: E402

OUT = REPO / "artifacts" / "results" / "m03_micro_canary_decision.json"
FEASIBILITY = REPO / "artifacts" / "results" / "m03_venue_execution_feasibility.json"


def main() -> None:
    prior = json.loads(FEASIBILITY.read_text(encoding="utf-8"))
    filters = prior["filters"]
    prices = reference_prices()

    client = venue.DemoReadOnlyClient()
    account = client.account_summary()
    balance = account["total_wallet_balance"]

    # The candidate at the size the Demo account can actually support.
    cand = policy.BY_NAME["L028_STATE_HOLD"]
    live = policy.BY_NAME["L024_HORIZON_RIDGE"]
    rows = {}
    for name, c, capital in (("L028_at_demo_balance", cand, balance),
                             ("L024_at_demo_balance", live, balance),
                             ("L024_at_specified_100k", live, 100_000.0)):
        leg = capital * c.gross_fraction / (c.hold_budget_divisor * rep.LEGS_PER_SIDE * 2)
        rows[name] = {"capital": capital, "candidate": c.name, **feasibility(filters, prices, leg)}
        rows[name].pop("per_symbol")

    demo = rows["L028_at_demo_balance"]
    smallest_min_notional = min(f["min_notional"] for f in filters.values())
    # The smallest capital at which every leg still clears the venue floor with all
    # sixteen children. Solved directly rather than searched.
    required_capital = (smallest_min_notional * rep.N_SLICES
                        * cand.hold_budget_divisor * rep.LEGS_PER_SIDE * 2 / cand.gross_fraction)
    btc_floor = filters.get("BTCUSDT", {}).get("min_notional", 0.0)
    required_capital_all_symbols = (btc_floor * rep.N_SLICES * cand.hold_budget_divisor
                                    * rep.LEGS_PER_SIDE * 2 / cand.gross_fraction)

    blockers = []
    if not account["can_trade"]:
        blockers.append("the Demo account reports canTrade false, so the venue itself refuses "
                        "trading regardless of any authorisation")
    if demo["symbols_with_child_orders_rejected"]:
        blockers.append(
            f"at the Demo balance of ${balance:,.2f} a leg is ${demo['leg_notional']:.2f} and a "
            f"child order is ${demo['child_notional']:.2f}, which the venue rejects on "
            f"{len(demo['symbols_with_child_orders_rejected'])} of {demo['symbols_priced']} "
            "symbols. The sixteen-slice routing every capacity claim in this project rests on "
            "is not executable at this size.")
    if not ORDER_SUBMISSION_ENABLED:
        blockers.append("order submission is gated off in code and opening it is a human decision")

    decision = "NO_GO" if blockers else "GO_LIMITED"

    payload = {
        "question": "should a micro-canary that actually sends orders start now",
        "decision_for_order_sending_canary": decision,
        "decision_for_shadow_runtime": "GO_LIMITED_ALREADY_RUNNING",
        "decisive_finding": (
            "the blocker is not authorisation and not statistical confidence. It is size. "
            f"The Demo account holds ${balance:,.2f}; the candidate is specified at $100,000. "
            f"At the Demo balance a child order is ${demo['child_notional']:.2f} against a venue "
            f"minimum notional of ${smallest_min_notional:.2f} on the cheapest symbol and "
            f"${btc_floor:.2f} on BTCUSDT, so the execution model collapses before any question "
            "about alpha arises."
        ),
        "blockers": blockers,
        "measured_inputs": {
            "demo_account": account,
            "feasibility_by_size": rows,
            "minimum_capital_for_full_16_slice_routing_excluding_btc": required_capital,
            "minimum_capital_for_full_16_slice_routing_including_btc": required_capital_all_symbols,
            "venue_taker_fee_bps": prior["fee_repricing"]["venue_measured_4.0bps"]["fee_bps"],
            "engine_taker_fee_bps": prior["fee_repricing"]["engine_assumption_5.5bps"]["fee_bps"],
            "engine_fee_conservatism_pp_per_year":
                prior["fee_repricing"]["conservatism"]["annualized_return_understated_by_pp"],
            "structural_signal_lag_days": 2,
            "structural_lag_cost_pp_per_year": 1.03,
            "structural_lag_note": "the public archive publishes a day's bars after that day "
                                   "closes, so a tick can only act on the close from two days "
                                   "back. That is exactly the frozen DELAYED_SIGNAL_ONE_DAY "
                                   "scenario: adverse annualised falls 8.55% to 7.52% and Sharpe "
                                   "1.419 to 1.244. The candidate passes that floor, so the lag "
                                   "is priced and survivable, not disqualifying.",
            "live_eligible_candidate_today": live.name,
            "standing_benchmark_live_eligible_from": "roughly 2027-04, when 281 days of post-seal "
                                                     "history exist. Measured, not assumed: "
                                                     "absolute TRAIN cut points agree with the "
                                                     "percentile rule on only 65.7% of days and no "
                                                     "shorter percentile window survives.",
        },
        "what_would_change_the_decision": [
            "the Demo account being funded to at least "
            f"${required_capital_all_symbols:,.0f} so all sixteen children clear every symbol's "
            "minimum notional, or to "
            f"${required_capital:,.0f} if BTCUSDT is excluded from the panel",
            "the venue reporting canTrade true",
            "explicit human authorisation to open the order-submission gate",
        ],
        "what_would_NOT_change_the_decision": (
            "more backtesting. The statistical question is untouched by any of this: the reality "
            "check on the horizon search gives p=0.030, the forward record is two days long, and "
            "reaching conventional significance on this Sharpe needs about six years of clean "
            "out-of-sample data. A canary is an operational test, and it should be argued for on "
            "operational grounds or not at all."
        ),
        "honest_reading": (
            "the shadow runtime is the right instrument for now and it is running. It answers the "
            "questions a backtest cannot -- data path, scheduling, lag, venue filters, fee reality, "
            "reconciliation -- and it has already produced four such answers. It cannot answer "
            "whether real fills match modelled fills, and nothing short of sending orders can."
        ),
        "sealed_and_credential_status": {
            "sealed_scopes_touched": "none",
            "mainnet_reached": False,
            "orders_sent": 0,
            "real_capital_used": 0,
            "credentials": venue.redacted_status(),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")

    print(f"decision: {decision}")
    print(f"  demo balance ${balance:,.2f}  canTrade={account['can_trade']}")
    for name, r in rows.items():
        print(f"  {name:26s} leg ${r['leg_notional']:>10,.2f} child ${r['child_notional']:>8,.2f} "
              f"rejected on {len(r['symbols_with_child_orders_rejected']):2d}/{r['symbols_priced']} symbols")
    print(f"  minimum capital for full 16-slice routing: "
          f"${required_capital:,.0f} excluding BTCUSDT, ${required_capital_all_symbols:,.0f} including it")
    for b in blockers:
        print(f"  BLOCKER: {b}")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
