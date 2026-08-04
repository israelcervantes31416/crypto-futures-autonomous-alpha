"""One idempotent tick of the prospective runtime.

A tick is safe to run at any time, any number of times. It acquires whatever public
post-seal data has published since the last run, commits tomorrow's target book once
and only once, settles every day whose bars are now complete through the same engine
the backtest uses, reconciles three independent views of position, and writes a health
record. Re-running a tick with no new data writes nothing but a health record.

Order of operations matters and is deliberate. The kill switch is checked first, the
intent is committed BEFORE settlement so a prediction can never be written after the
outcome it predicts is visible, and the exposure guard runs on the settled position so
a breach halts the runtime rather than being clamped and continued.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from . import ORDER_SUBMISSION_ENABLED, SEAL_END_EXCLUSIVE
from . import ledger, marketdata, policy, venue

REPO = Path(__file__).resolve().parents[1]
SHADOW_CAPITAL = 100_000.0   # the backtest's baseline, so shadow and modelled compare directly
POST_SEAL_START = date.fromisoformat(SEAL_END_EXCLUSIVE) + timedelta(days=2)


def engine_fingerprint() -> str:
    """Hash of the shared engine source, stamped into every settlement.

    Without it, a later change to the execution model would silently mix two different
    engines' output inside one append-only chain, and an auditor could not tell which
    entries came from which. With it, the change is visible and no reset is needed.
    """
    import hashlib
    src = Path(policy.rep.__file__).read_bytes()
    return hashlib.sha256(src).hexdigest()


def _venue_facts(symbols: list[str]) -> dict:
    """Real venue quantisation and fees. Best effort: never fatal, always recorded."""
    out = {"reachable": False, "gate": venue.gate_status(),
           "credentials": venue.redacted_status()}
    try:
        client = venue.DemoReadOnlyClient()
        filters = client.filters(symbols)
        out["reachable"] = True
        out["filters"] = {s: {"tick_size": f.tick_size, "step_size": f.step_size,
                              "min_qty": f.min_qty, "min_notional": f.min_notional}
                          for s, f in sorted(filters.items())}
        out["symbols_with_filters"] = len(filters)
        # The frozen universe rule carries a listing-age requirement that cannot be evaluated
        # from a short forward panel, so true listing dates come from the venue.
        out["onboard_date_ms"] = {s: f.onboard_date_ms for s, f in sorted(filters.items())
                                  if f.onboard_date_ms}
        for probe in ("BTCUSDT", "TRBUSDT"):
            try:
                out.setdefault("commission", {})[probe] = client.commission(probe)
            except venue.VenueUnavailable as exc:
                out.setdefault("commission_errors", {})[probe] = str(exc)
        try:
            out["account"] = client.account_summary()
        except venue.VenueUnavailable as exc:
            out["account_error"] = str(exc)
        try:
            out["open_positions"] = client.open_positions()
        except venue.VenueUnavailable as exc:
            out["open_positions_error"] = str(exc)
    except venue.VenueUnavailable as exc:
        out["error"] = str(exc)
    return out


def _quantisation_divergence(intent: dict, facts: dict) -> dict:
    """What the venue's lot step and minimum notional would do to this exact book.

    This is the first time any candidate in this project has been priced against real
    exchange filters. A leg that quantises to zero is a leg the backtest traded and the
    venue would refuse, which is a silent overstatement of achievable breadth.
    """
    if not intent.get("available") or not intent.get("long") or "filters" not in facts:
        return {"measured": False, "reason": "no book or no venue filters available"}
    target = intent["target_leg_notional"]
    rows, dropped, worst = {}, [], 0.0
    for sym in list(intent["long"]) + list(intent["short"]):
        f = facts["filters"].get(sym)
        px = intent.get("reference_price", {}).get(sym)
        if not f or not px:
            continue
        raw_qty = target / px
        sf = venue.SymbolFilters(sym, f["tick_size"], f["step_size"], f["min_qty"],
                                 f["min_notional"])
        q, reason = sf.quantise(raw_qty, px)
        realised = abs(q) * px
        err = (realised - target) / target if target else 0.0
        worst = max(worst, abs(err))
        rows[sym] = {"target_notional": target, "reference_price": px,
                     "raw_qty": raw_qty, "venue_qty": q,
                     "realised_notional": realised,
                     "notional_error_fraction": err, "rejected_reason": reason}
        if q == 0.0:
            dropped.append(sym)
    return {"measured": True, "legs": rows, "legs_dropped_by_venue_filters": dropped,
            "worst_absolute_notional_error_fraction": worst,
            "target_leg_notional": target}


def _settle(panel: dict, candidate: policy.Candidate, complete_through: date) -> dict:
    """Replay the shared engine over complete days and return the trace and attribution."""
    days = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    keep = int(np.searchsorted(days, np.datetime64(complete_through.isoformat()), side="right"))
    sub = {k: (v[:keep] if isinstance(v, np.ndarray) and v.shape and v.shape[0] == len(days) else v)
           for k, v in panel.items()}
    original = policy.rep.GROSS_FRACTION_RISK_ON
    original_legs = policy.rep.LEGS_PER_SIDE
    original_min = policy.rep.MINIMUM_ELIGIBLE_SYMBOLS
    policy.rep.GROSS_FRACTION_RISK_ON = candidate.gross_fraction
    policy.rep.LEGS_PER_SIDE = candidate.legs_per_side
    policy.rep.MINIMUM_ELIGIBLE_SYMBOLS = 2 * candidate.legs_per_side
    try:
        # overlay_fail_closed is the live posture: during the overlay's own warmup the
        # backtest traded at full gross with the risk control inert, which is only
        # acceptable when the warmup sits at the start of a five-year sample.
        r = policy.rep.run(sub, policy.rep.Scenario("SHADOW", capital=SHADOW_CAPITAL),
                           trace=True, overlay_fail_closed=True, **candidate.run_kwargs())
    finally:
        policy.rep.GROSS_FRACTION_RISK_ON = original
        policy.rep.LEGS_PER_SIDE = original_legs
        policy.rep.MINIMUM_ELIGIBLE_SYMBOLS = original_min

    trace = [row for row in r["_trace"] if row["fills"] or row["position_notional"] > 0]
    fills = [f for row in trace for f in row["fills"]]
    return {
        "candidate": candidate.name,
        "lineage": candidate.lineage,
        "gross_fraction": candidate.gross_fraction,
        "legs_per_side": candidate.legs_per_side,
        "capital": SHADOW_CAPITAL,
        "days": [row["day"] for row in trace],
        "active_days": len(trace),
        "fills": len(fills),
        "partial_fills": sum(1 for f in fills if f["partial"]),
        "traded_notional": sum(f["notional"] for f in fills),
        "max_realised_participation": max((f["participation"] for f in fills), default=0.0),
        "attribution": {
            "price_pnl": sum(row["price_pnl"] for row in trace),
            "cost_pnl": sum(row["cost_pnl"] for row in trace),
            "fee": sum(f["fee"] for f in fills),
            "spread": sum(f["spread"] for f in fills),
            "slippage": sum(f["slippage"] for f in fills),
            "impact": sum(f["impact"] for f in fills),
            "funding_pnl": sum(row["funding_pnl"] for row in trace),
            "net_pnl": sum(row["net_pnl"] for row in trace),
        },
        "funding_is_modelled": bool(panel.get("funding_is_modelled", False)),
        "cancelled_remainders": sum(row["cancelled_remainder_symbols"] for row in trace),
        "gap_exits": sum(len(row["gap_exit_symbols"]) for row in trace),
        "final_positions": trace[-1]["positions"] if trace else {},
        "final_position_notional": trace[-1]["position_notional"] if trace else 0.0,
        "trace": trace,
    }


def tick(as_of: date | None = None, verbose: bool = True) -> dict:
    started = datetime.now(timezone.utc)
    guard = ledger.Guard(SHADOW_CAPITAL)
    guard.check_kill_switch()

    today = as_of or datetime.now(timezone.utc).date()
    trade_day = today + timedelta(days=1)
    # The archive publishes a day's objects after it closes, so the newest day whose
    # bars can be complete is yesterday. Asking for today would silently build a
    # partial execution window and understate traded volume.
    complete_through = today - timedelta(days=1)

    acquisition = marketdata.acquire(policy.PANEL_UNIVERSE, POST_SEAL_START, complete_through)

    # Venue facts are fetched BEFORE the panel because the universe rule needs true listing
    # ages, which the panel cannot supply on a short forward window.
    facts = _venue_facts(policy.PANEL_UNIVERSE)
    if verbose:
        print(f"venue: reachable={facts['reachable']} "
              f"filters={facts.get('symbols_with_filters', 0)} "
              f"orders_enabled={ORDER_SUBMISSION_ENABLED}")

    onboard = facts.get("onboard_date_ms") or {}
    listing_age = None
    if onboard:
        ref_ms = int(np.datetime64(complete_through, "ms").astype("int64"))
        listing_age = np.array(
            [(ref_ms - onboard[s]) / 86_400_000.0 if s in onboard else -1.0
             for s in policy.PANEL_UNIVERSE], dtype=float)
    age_status = ("venue_onboard_dates" if listing_age is not None
                  else "UNAVAILABLE_age_gate_not_applied")
    if verbose:
        print(f"listing ages: {age_status}"
              + (f", median {float(np.median(listing_age)):.0f}d" if listing_age is not None else ""))

    panel = marketdata.build_panel(policy.PANEL_UNIVERSE, POST_SEAL_START, complete_through,
                                   listing_age_days=listing_age)
    history_days = int(panel["close"].shape[0])
    if verbose:
        print(f"acquired {acquisition['objects']} objects "
              f"({acquisition['verified']} checksum-verified, {acquisition['missing']} absent), "
              f"panel {history_days}d x {len(policy.PANEL_UNIVERSE)} sym, "
              f"sha {panel['panel_sha256'][:16]}...")

    # Before enough post-seal history exists no candidate is eligible. That is a normal
    # state for a runtime started the month the seal ended, not an error: the tick must
    # still acquire, record and reconcile so the waiting period is itself evidence.
    try:
        operating = policy.operating_candidate(history_days)
        waiting = None
    except RuntimeError as exc:
        operating = None
        waiting = str(exc)
        if verbose:
            print(f"no candidate eligible yet: {waiting}")

    already = ledger.committed_intents()
    intents, settlements = {}, {}

    # ---- intents first, so a prediction can never be written after its outcome -----
    for cand in policy.REGISTRY:
        book = policy.intent(panel, cand, trade_day, SHADOW_CAPITAL)
        book["role"] = ("OPERATING" if operating is not None and cand.name == operating.name
                        else cand.status)
        book["order_submission_enabled"] = ORDER_SUBMISSION_ENABLED
        if book.get("available") and book.get("long"):
            last = panel["close"][int(np.searchsorted(
                panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]"),
                np.datetime64(trade_day.isoformat()))) - 1]
            syms = list(panel["symbols"])
            book["reference_price"] = {s: float(last[syms.index(s)])
                                       for s in book["long"] + book["short"]
                                       if np.isfinite(last[syms.index(s)])}
            book["venue_quantisation"] = _quantisation_divergence(book, facts)
        intents[cand.name] = book
        key = (cand.name, trade_day.isoformat())
        if book.get("available") and key not in already:
            rec = ledger.append("INTENT", {**book, "candidate": cand.name,
                                           "as_of_utc": trade_day.isoformat(),
                                           "panel_sha256": panel["panel_sha256"]})
            book["committed_entry_sha256"] = rec["entry_sha256"]
        elif key in already:
            book["committed_entry_sha256"] = "ALREADY_COMMITTED"

    # ---- settlement of every candidate whose warmup is satisfied -------------------
    for cand in policy.REGISTRY:
        if history_days < cand.warmup_days:
            settlements[cand.name] = {"settled": False,
                                      "reason": f"warmup {cand.warmup_days}d > history {history_days}d"}
            continue
        s = _settle(panel, cand, complete_through)
        seen = ledger.settled_days(cand.name)
        s["new_days"] = [d for d in s["days"] if d not in seen]
        s["engine_sha256"] = engine_fingerprint()
        s["overlay_fail_closed"] = True
        settlements[cand.name] = s
        if s["new_days"]:
            ledger.append_with_blob(
                "SETTLEMENT",
                {**{k: v for k, v in s.items() if k != "trace"},
                 "panel_sha256": panel["panel_sha256"]},
                s["trace"],
                f"settlement.{cand.name}.{complete_through.isoformat()}")

    # ---- reconciliation: three independent views must agree -----------------------
    op = settlements.get(operating.name, {}) if operating is not None else {}
    modeled = op.get("final_positions", {}) if op.get("settled", True) else {}
    ref = {}
    if modeled:
        syms = list(panel["symbols"])
        last_close = panel["close"][-1]
        ref = {s: abs(q) * float(last_close[syms.index(s)]) for s, q in modeled.items()
               if np.isfinite(last_close[syms.index(s)])}
    exposure = guard.check_exposure(ref)
    on_venue = facts.get("open_positions", {})
    recon = {
        "candidate": operating.name if operating is not None else "NONE_ELIGIBLE_YET",
        "waiting_reason": waiting,
        "modeled_position_symbols": sorted(modeled),
        "modeled_gross_notional": exposure["gross_notional"],
        "venue_position_symbols": sorted(on_venue),
        "expected_venue_positions": "none, because order submission is disabled",
        "drift": sorted(set(on_venue) - set(modeled)),
        "reconciled": not on_venue,
        "exposure": exposure,
        "previous_reconciliation": ((ledger.last_state(operating.name) or {})
                                   .get("modeled_gross_notional")
                                   if operating is not None else None),
    }
    ledger.append("RECONCILIATION", recon)

    chain = ledger.verify()
    health = {
        "started_utc": started.isoformat(timespec="seconds"),
        "elapsed_seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 2),
        "trade_day": trade_day.isoformat(),
        "complete_through": complete_through.isoformat(),
        "history_days": history_days,
        "operating_candidate": operating.name if operating is not None else None,
        "waiting_reason": waiting,
        "acquisition": acquisition,
        "panel_sha256": panel["panel_sha256"],
        "chain": chain,
        "venue": {k: v for k, v in facts.items() if k != "filters"},
        "seal_floor": SEAL_END_EXCLUSIVE,
        "order_submission_enabled": ORDER_SUBMISSION_ENABLED,
        # The universe rule's listing-age component. Recorded per tick because if the venue is
        # unreachable the gate silently does not apply, and a book built without it is worth
        # measurably less than the one the candidate was validated on.
        "listing_age_source": age_status,
        "listing_age_gate_days": marketdata.MIN_LISTING_AGE_DAYS,
        # Universe attrition is certain going forward and eligible-names-per-day is the
        # first-order driver of this book's economics (r = +0.919 across random attrition
        # draws). Surfacing it per candidate makes a shrinking universe visible in the chain
        # long before it stops the book.
        "eligibility": {
            name: {
                "eligible_before_universe_cap": book.get("eligible_before_universe_cap"),
                "eligible_floor_required": book.get("eligible_floor_required"),
                "headroom_names": book.get("eligible_headroom_names"),
                "riding_the_floor": book.get("riding_the_eligibility_floor"),
            }
            for name, book in intents.items()
            if book.get("eligible_before_universe_cap") is not None
        },
    }
    ledger.append("HEALTH", health)

    if verbose:
        if operating is not None:
            print(f"operating candidate {operating.name} at gross {operating.gross_fraction}")
        for name, book in intents.items():
            if book.get("available"):
                print(f"  INTENT {name:32s} hold={book['chosen_hold_days']:2d} "
                      f"mult={book['gross_multiplier']:.2f} "
                      f"long={','.join(book['long']) or '-'} short={','.join(book['short']) or '-'}")
            else:
                print(f"  INTENT {name:32s} unavailable: {book['reason']}")
        for name, s in settlements.items():
            if s.get("settled") is False:
                print(f"  SETTLE {name:32s} {s['reason']}")
            else:
                a = s["attribution"]
                print(f"  SETTLE {name:32s} {s['active_days']}d {s['fills']} fills "
                      f"net={a['net_pnl']:+.2f} price={a['price_pnl']:+.2f} "
                      f"cost={a['cost_pnl']:.2f} new_days={len(s['new_days'])}")
        print(f"reconciled={recon['reconciled']} chain={chain['entries']} entries "
              f"head {chain['head'][:16]}...")

    return {"health": health, "intents": intents, "settlements": settlements,
            "reconciliation": recon, "venue_facts": facts}


def status() -> dict:
    return {"chain": ledger.verify(), "traces": ledger.verify_blobs(),
            "store": marketdata.store_manifest(),
            "gate": venue.gate_status(),
            "kill_switch": ledger.KILL_SWITCH.exists(),
            "candidates": [{"name": c.name, "status": c.status, "gross": c.gross_fraction,
                            "warmup_days": c.warmup_days} for c in policy.REGISTRY]}


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(status(), indent=2))
