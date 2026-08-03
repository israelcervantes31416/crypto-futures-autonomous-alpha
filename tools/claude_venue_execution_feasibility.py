"""Is the sixteen-slice execution model actually executable on the real venue?

Every capacity claim this project has made rests on splitting each leg into sixteen
15-minute child orders. That model was never checked against the venue's own order
filters, because until now nothing in the repository knew what they were. Two filters
can invalidate it outright:

  MIN_NOTIONAL  a child order below the minimum is rejected, not shrunk. At $100k with
                gross 0.30 a leg is $750 and a child order is $47, which is near the
                floor for some symbols and under it for others.
  LOT_SIZE      quantity is quantised to a step. On a $47 child order a coarse step is
                a large relative error, and on the leg it accumulates.

If children are rejected the router must consolidate into fewer, larger orders, which
raises participation per bar and therefore impact -- so an infeasibility here is not a
cosmetic issue, it directly attacks the capacity result.

The fee assumption is priced in the same pass. The engine charges 5.5 bp taker
baseline and 6.0 bp adverse; Demo reports 4.0 bp at tier 0. That difference is worth
measuring rather than describing.

Read-only GET against Binance Demo for the filters. No orders, no mainnet, no capital.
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
from runtime import marketdata, policy, venue  # noqa: E402

OUT = REPO / "artifacts" / "results" / "m03_venue_execution_feasibility.json"
CAPITALS = [100_000.0, 1_000_000.0]
REAL_TAKER_BPS = 4.0   # measured on Demo tier 0, both BTCUSDT and TRBUSDT


def reference_prices() -> dict[str, float]:
    """Latest post-seal close per symbol. Prices only set the notional-to-quantity map."""
    end = date.today() - timedelta(days=1)
    panel = marketdata.build_panel(policy.PANEL_UNIVERSE, marketdata.SEAL_FLOOR + timedelta(days=2), end)
    close = panel["close"]
    syms = [str(s) for s in panel["symbols"]]
    out = {}
    for j, s in enumerate(syms):
        col = close[:, j]
        good = col[np.isfinite(col)]
        if good.size:
            out[s] = float(good[-1])
    return out


def feasibility(filters: dict, prices: dict[str, float], leg_notional: float) -> dict:
    """Quantise one leg and its sixteen children against the venue's real filters."""
    n = rep.N_SLICES
    child_target = leg_notional / n
    rows, rejected_children, undeliverable, leg_err = {}, [], [], []
    for sym, px in sorted(prices.items()):
        f = filters.get(sym)
        if f is None:
            undeliverable.append(sym)
            continue
        sf = venue.SymbolFilters(sym, f["tick_size"], f["step_size"], f["min_qty"],
                                 f["min_notional"])
        leg_q, leg_reason = sf.quantise(leg_notional / px, px)
        child_q, child_reason = sf.quantise(child_target / px, px)
        realised_leg = abs(leg_q) * px
        realised_child = abs(child_q) * px
        rows[sym] = {
            "reference_price": px,
            "step_size": f["step_size"], "min_qty": f["min_qty"],
            "min_notional": f["min_notional"],
            "leg_target_notional": leg_notional,
            "leg_realised_notional": realised_leg,
            "leg_error_fraction": (realised_leg - leg_notional) / leg_notional,
            "leg_rejected": leg_reason,
            "child_target_notional": child_target,
            "child_realised_notional": realised_child,
            "child_error_fraction": ((realised_child - child_target) / child_target
                                     if child_target else 0.0),
            "child_rejected": child_reason,
            "min_slices_that_clear_filters": (
                int(np.floor(leg_notional / max(f["min_notional"], f["min_qty"] * px)))
                if max(f["min_notional"], f["min_qty"] * px) > 0 else n),
        }
        if child_reason:
            rejected_children.append(sym)
        if leg_reason:
            undeliverable.append(sym)
        leg_err.append(abs(rows[sym]["leg_error_fraction"]))

    feasible = [s for s, r in rows.items() if r["min_slices_that_clear_filters"] >= n]
    return {
        "leg_notional": leg_notional,
        "child_notional": child_target,
        "slices": n,
        "symbols_priced": len(rows),
        "symbols_with_child_orders_rejected": sorted(rejected_children),
        "symbols_undeliverable_at_leg_level": sorted(set(undeliverable)),
        "symbols_supporting_full_16_slice_routing": len(feasible),
        "worst_leg_notional_error_fraction": max(leg_err) if leg_err else 0.0,
        "median_leg_notional_error_fraction": float(np.median(leg_err)) if leg_err else 0.0,
        "per_symbol": rows,
    }


def fee_repricing() -> dict:
    """What the standing candidate's economics look like at the fee the venue charges."""
    panel = rep.load_panel()
    idio = rep.idio_share_rank(panel)
    kwargs = dict(lookback_days=14, hold_days=5, causal_volume=True,
                  state_hold={"terciles": [1 / 3, 2 / 3], "low": 0, "mid": 10, "high": 3},
                  idio_rank_cache=idio)
    original = rep.GROSS_FRACTION_RISK_ON
    rep.GROSS_FRACTION_RISK_ON = 0.40  # the risk-honest operating gross
    out = {}
    try:
        for label, fee in (("engine_assumption_5.5bps", 5.5), ("venue_measured_4.0bps", REAL_TAKER_BPS)):
            costs = dict(rep.BASELINE_COSTS)
            costs["fee_bps"] = fee
            r = rep.run(panel, rep.Scenario(label, costs=costs), **kwargs)
            out[label] = {"fee_bps": fee, "annualized_return": r["annualized_return"],
                          "daily_sharpe": r["daily_sharpe"],
                          "max_drawdown_fraction": r["max_drawdown_fraction"],
                          "total_cost": r["cost_pnl"],
                          "gross_traded_notional": r["gross_traded_notional"],
                          "total_pnl": r["total_pnl"]}
    finally:
        rep.GROSS_FRACTION_RISK_ON = original
    a, b = out["engine_assumption_5.5bps"], out["venue_measured_4.0bps"]
    out["conservatism"] = {
        "annualized_return_understated_by_pp": (b["annualized_return"] - a["annualized_return"]) * 100,
        "cost_overcharged_dollars": a["total_cost"] - b["total_cost"],
        "reading": "the engine's fee is higher than the venue's, so the reported economics "
                   "are conservative on this line. It is not promotion evidence: the fee "
                   "assumption is not being lowered, only priced.",
    }
    return out


def main() -> None:
    try:
        client = venue.DemoReadOnlyClient()
        raw = client.filters(policy.PANEL_UNIVERSE)
        filters = {s: {"tick_size": f.tick_size, "step_size": f.step_size,
                       "min_qty": f.min_qty, "min_notional": f.min_notional}
                   for s, f in raw.items()}
        commission = {}
        for probe in ("BTCUSDT", "ETHUSDT", "TRBUSDT", "ADAUSDT"):
            try:
                commission[probe] = client.commission(probe)
            except venue.VenueUnavailable as exc:
                commission[probe] = {"error": str(exc)}
    except venue.VenueUnavailable as exc:
        raise SystemExit(f"venue unavailable: {exc}")

    prices = reference_prices()
    print(f"filters for {len(filters)} of {len(policy.PANEL_UNIVERSE)} panel symbols; "
          f"reference prices for {len(prices)}")

    report = {}
    for capital in CAPITALS:
        for cand in policy.REGISTRY:
            if cand.status == "COMPETITOR_NO_PASS":
                continue
            leg = capital * cand.gross_fraction / (cand.hold_budget_divisor * rep.LEGS_PER_SIDE * 2)
            key = f"{cand.name}@{int(capital):d}"
            r = feasibility(filters, prices, leg)
            report[key] = r
            print(f"\n{key}: leg ${leg:,.0f}  child ${r['child_notional']:,.2f}")
            print(f"  child orders rejected on {len(r['symbols_with_child_orders_rejected'])} symbols: "
                  f"{', '.join(r['symbols_with_child_orders_rejected'][:8]) or 'none'}")
            print(f"  full 16-slice routing feasible on {r['symbols_supporting_full_16_slice_routing']}"
                  f"/{r['symbols_priced']} symbols")
            print(f"  leg notional error: median {r['median_leg_notional_error_fraction']*100:.3f}%  "
                  f"worst {r['worst_leg_notional_error_fraction']*100:.3f}%")

    fees = fee_repricing()
    print(f"\nfee repricing at the risk-honest gross 0.40:")
    for k in ("engine_assumption_5.5bps", "venue_measured_4.0bps"):
        print(f"  {k:26s} ann {fees[k]['annualized_return']*100:.2f}%  "
              f"sharpe {fees[k]['daily_sharpe']:.3f}  cost ${fees[k]['total_cost']:,.0f}")
    print(f"  the engine understates annual return by "
          f"{fees['conservatism']['annualized_return_understated_by_pp']:.3f} pp on fees alone")

    payload = {
        "question": "is the sixteen-slice execution model executable under the venue's real "
                    "order filters, and what does the real fee do to the economics",
        "venue": {"environment": "BINANCE_DEMO_TESTNET_ONLY", "method": "GET",
                  "orders_sent": 0, "mainnet": False,
                  "credentials": venue.redacted_status()},
        "commission_measured": commission,
        "filters": filters,
        "reference_prices": prices,
        "feasibility": report,
        "fee_repricing": fees,
        "limits_declared": "filters and fees are Demo values. Demo matched mainnet on fee tier "
                           "in the earlier preflight but Demo is not mainnet, and a production "
                           "fee tier is not transferable from it.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
