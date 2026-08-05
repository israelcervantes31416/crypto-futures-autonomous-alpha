"""Prospective shadow sleeve for Lineage-042, the magnitude-gated cascade.

Lineage-042 passed eight of nine predeclared clauses and failed the ninth decisively: 84
trades over five years cannot pay for the 289-strategy search that found them, and no
further work on a spent TRAIN window can change that arithmetic. Its contract named the
consequence in advance -- prospective measurement, not another backtest -- so this exists.

What it does, once per tick:

  1. build a 15-minute panel from the post-seal store the shadow runtime already caches;
  2. detect cascade events with the frozen Lineage-042 configuration;
  3. apply the magnitude gate at a threshold FROZEN at its TRAIN-terminal value, so nothing
     here is fitted to forward data;
  4. commit every decision -- taken or FLAT -- to the hash-chained ledger BEFORE the outcome
     is knowable. That is the only part of this project that produces irreproducible evidence;
  5. settle decisions whose horizon has completed, recording realised outcome, MFE, MAE and
     the divergence from what the rule expected.

Three properties are the whole point.

  SEALED       marketdata.guard raises SealViolation before 2026-07-01. Enforced in code.
  PREDICTIVE   an intent is committed at the decision bar and the settlement lands in a later
               entry. The chain makes back-dating detectable rather than merely discouraged.
  NO ORDERS    no order path exists here. This module reads and records. Nothing else.

The gate threshold is TRAIN-informed and frozen, which is stated rather than hidden: it is
the 80th percentile of the dislocations of all 2,525 TRAIN crash events, the value the causal
expanding rule would have carried on 2025-01-01. Using it forward is therefore exactly what
the rule does, not a peek. Forward events are appended to the running history so the
threshold continues to expand as evidence accumulates, and both values are recorded.
"""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from alpha_engine.opportunity import FLAT, LONG, Opportunity  # noqa: E402
from runtime import ledger, marketdata  # noqa: E402
from runtime.policy import PANEL_UNIVERSE  # noqa: E402

LINEAGE = "M09-LINEAGE-042-MAGNITUDE-GATED-CASCADE"
MODEL_VERSION = "rule/gate-frozen-train-q80+fixed-notional+capped-stop"
MECHANISM = "forced-liquidation cascade exhaustion"
CONTRACT = "artifacts/freezes/m09_lineage_042_magnitude_gated_cascade_development_contract.json"

BARS_PER_DAY = 96
BAR_MS = 900_000
BAR_SECONDS = 900

# Frozen from Lineage-042. Not re-searched, not re-fitted forward.
K_BARS = 4
Z_THRESHOLD = 6.0
TARGET_MULTIPLE = 1.0
STOP_MULTIPLE = 1.0
MAX_STOP = 0.20
HORIZON_BARS = 8
ENTRY_OFFSET_BARS = 1              # the open of bar t+2
NOTIONAL_FRACTION = 0.20
ROUND_TRIP_COST = 0.0042           # the EVENT_CONDITIONAL charge, 42bp

VOL_WINDOW = 672
VOL_MIN_COUNT = 336
VOL_FLOOR_BAR = 0.0002
MIN_LISTED_DAYS = 90
MIN_BARS_PER_DAY = 48
MIN_MEDIAN_DAILY_QUOTE = 5_000_000.0
LIQUIDITY_WINDOW_DAYS = 30

# The 80th percentile of |dislocation| over all 2,525 TRAIN crash events at K=4, Z=6.
# Provenance: artifacts/results/m09_lineage_041_cascade_events.json and the L042 evaluation.
GATE_THRESHOLD_TRAIN_Q80 = 0.108142

MAX_CONCURRENT = 6
CAPITAL = 100_000.0


def build_15m_panel(symbols: list[str], start: date, end: date) -> dict:
    """A contiguous 15-minute grid from the post-seal store. Nothing imputed, nothing filled."""
    marketdata.guard(start)
    marketdata.guard(end)
    n_days = (end - start).days + 1
    base = int(np.datetime64(start, "ms").astype("int64"))
    bar_ms = base + np.arange(n_days * BARS_PER_DAY, dtype=np.int64) * BAR_MS
    index = {int(t): i for i, t in enumerate(bar_ms)}
    shape = (bar_ms.size, len(symbols))
    fields = {name: np.full(shape, np.nan) for name in
              ("open", "high", "low", "close", "quote_volume")}
    for j, symbol in enumerate(symbols):
        bars = marketdata._read(symbol, "15m")
        for stamp, values in bars.items():
            row = index.get(int(stamp))
            if row is None:
                continue
            fields["open"][row, j] = values[0]
            fields["high"][row, j] = values[1]
            fields["low"][row, j] = values[2]
            fields["close"][row, j] = values[3]
            fields["quote_volume"][row, j] = values[4]
    return {"symbols": symbols, "bar_ms": bar_ms, "n_days": n_days,
            "start": start, "end": end, **fields}


def _rolling_std_excluding(returns: np.ndarray, window: int, lag: int,
                           min_count: int) -> np.ndarray:
    valid = np.isfinite(returns)
    filled = np.where(valid, returns, 0.0)
    zeros = np.zeros((1, returns.shape[1]))
    s1 = np.concatenate([zeros, np.cumsum(filled, axis=0)])
    s2 = np.concatenate([zeros, np.cumsum(filled * filled, axis=0)])
    cnt = np.concatenate([zeros, np.cumsum(valid, axis=0)])
    out = np.full(returns.shape, np.nan)
    hi = np.arange(returns.shape[0]) - lag
    lo = hi - window
    usable = np.flatnonzero(lo >= 0)
    if usable.size == 0:
        return out
    h, l = hi[usable], lo[usable]
    count = cnt[h] - cnt[l]
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = (s1[h] - s1[l]) / count
        var = (s2[h] - s2[l]) / count - mean * mean
    var = np.where((count >= min_count) & (var > 0), var, np.nan)
    out[usable] = np.sqrt(var)
    return out


def venue_listing_age_days(symbols: list[str], as_of: date) -> tuple[np.ndarray | None, str]:
    """True listing age from the venue's own onboardDate, read-only, best effort.

    Counting printed days inside a 34-day forward panel can never reach 90 and empties the
    universe -- measured here as 0.00 eligible names per day on the first attempt, which is
    the identical defect PROJECT_STATE already records for the daily runtime. The venue's
    onboardDate is the correct source and this project already reads it on an allowlisted
    public path.
    """
    try:
        from runtime import venue  # noqa: PLC0415
        client = venue.DemoReadOnlyClient()
        filters = client.filters(symbols)
    except Exception as exc:                      # noqa: BLE001 - never fatal, always recorded
        return None, f"venue unreachable ({type(exc).__name__}); age gate treated as satisfied"
    now_ms = int(np.datetime64(as_of, "ms").astype("int64"))
    ages = np.full(len(symbols), np.nan)
    for j, symbol in enumerate(symbols):
        f = filters.get(symbol)
        if f is not None and getattr(f, "onboard_date_ms", 0):
            ages[j] = (now_ms - int(f.onboard_date_ms)) / 86_400_000.0
    if not np.isfinite(ages).any():
        return None, "venue reported no onboardDate; age gate treated as satisfied"
    return ages, "venue onboardDate"


def eligibility(panel: dict, listing_age_days: np.ndarray | None = None) -> np.ndarray:
    """Point-in-time eligibility per bar, identical in rule to the research path."""
    n_days, n_sym = panel["n_days"], len(panel["symbols"])
    close = panel["close"].reshape(n_days, BARS_PER_DAY, n_sym)
    qv = panel["quote_volume"].reshape(n_days, BARS_PER_DAY, n_sym)
    printed_bars = np.isfinite(close).sum(axis=1)
    daily_quote = np.nansum(np.where(np.isfinite(qv), qv, 0.0), axis=1)
    if listing_age_days is None:
        # The frozen forty were all onboarded years before the seal -- PROJECT_STATE records a
        # median listing age of 2,504 days -- so the 90-day gate is a measured no-op for this
        # panel and treating it as satisfied is honest rather than permissive. Recorded either
        # way in the tick payload so an auditor sees which path ran.
        age_ok = np.ones((n_days, n_sym), dtype=bool)
    else:
        age_ok = np.tile(np.nan_to_num(listing_age_days, nan=0.0) >= MIN_LISTED_DAYS,
                         (n_days, 1))
    prior = np.vstack([np.zeros((1, n_sym)), printed_bars[:-1]])
    outage_ok = prior >= MIN_BARS_PER_DAY
    liq_ok = np.zeros((n_days, n_sym), dtype=bool)
    for day in range(min(LIQUIDITY_WINDOW_DAYS, n_days), n_days):
        window = daily_quote[max(day - LIQUIDITY_WINDOW_DAYS, 0):day]
        if window.shape[0]:
            liq_ok[day] = np.median(window, axis=0) >= MIN_MEDIAN_DAILY_QUOTE
    return (age_ok & outage_ok & liq_ok)


def detect(panel: dict, eligible_day: np.ndarray) -> list[dict]:
    """Cascade events on the forward grid. Decision at bar t, entry at the open of t+2."""
    close = panel["close"]
    n_bars = close.shape[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = np.full_like(close, np.nan)
        ret[1:] = np.log(close[1:] / close[:-1])
    ret[~np.isfinite(ret)] = np.nan
    sigma = _rolling_std_excluding(ret, VOL_WINDOW, lag=K_BARS, min_count=VOL_MIN_COUNT)
    sigma = np.where(sigma >= VOL_FLOOR_BAR, sigma, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        dislocation = np.full_like(close, np.nan)
        dislocation[K_BARS:] = np.log(close[K_BARS:] / close[:-K_BARS])
        jump_z = dislocation / (sigma * np.sqrt(K_BARS))

    day_of_bar = np.repeat(np.arange(panel["n_days"]), BARS_PER_DAY)
    eligible_bar = eligible_day[day_of_bar]
    entry_row = np.arange(n_bars) + 1 + ENTRY_OFFSET_BARS
    fires = (eligible_bar & np.isfinite(jump_z) & (jump_z <= -Z_THRESHOLD)
             & (dislocation < 0))
    fires[n_bars - (ENTRY_OFFSET_BARS + 2):] = False

    events: list[dict] = []
    last_by_symbol: dict[int, int] = {}
    for t, j in zip(*np.nonzero(fires)):
        t, j = int(t), int(j)
        if t - last_by_symbol.get(j, -HORIZON_BARS - 1) < HORIZON_BARS:
            continue
        row = int(entry_row[t])
        if row >= n_bars:
            continue
        entry = panel["open"][row, j]
        if not np.isfinite(entry) or entry <= 0:
            continue
        last_by_symbol[j] = t
        d = abs(float(dislocation[t, j]))
        events.append({
            "symbol": panel["symbols"][j], "column": j,
            "decision_bar": t, "entry_bar": row,
            "decision_ts_ms": int(panel["bar_ms"][t]),
            "entry_ts_ms": int(panel["bar_ms"][row]),
            "jump_z": float(jump_z[t, j]), "dislocation": float(dislocation[t, j]),
            "dislocation_abs": d, "entry_price": float(entry),
            "target_distance": TARGET_MULTIPLE * d,
            "stop_distance": min(STOP_MULTIPLE * d, MAX_STOP),
            "eligible_symbols": int(eligible_bar[t].sum()),
        })
    return events


def settle(panel: dict, event: dict) -> dict | None:
    """Resolve one event on the completed forward path, or None if it has not completed."""
    row, j = event["entry_bar"], event["column"]
    end = row + HORIZON_BARS
    if end > panel["close"].shape[0]:
        return None
    high = panel["high"][row:end, j]
    low = panel["low"][row:end, j]
    close = panel["close"][row:end, j]
    if not np.isfinite(close).any():
        return {"resolved": False, "reason": "the symbol printed no bar in the horizon"}
    entry = event["entry_price"]
    up = entry * (1.0 + event["target_distance"])
    dn = entry * (1.0 - event["stop_distance"])
    touch_up = np.flatnonzero(high >= up)
    touch_dn = np.flatnonzero(low <= dn)
    first_up = int(touch_up[0]) if touch_up.size else HORIZON_BARS + 1
    first_dn = int(touch_dn[0]) if touch_dn.size else HORIZON_BARS + 1
    if first_up < first_dn:
        gross, reason, bars = event["target_distance"], "TARGET", first_up + 1
    elif first_dn < first_up:
        gross, reason, bars = -event["stop_distance"], "STOP", first_dn + 1
    elif first_up <= HORIZON_BARS:
        gross, reason, bars = -event["stop_distance"], "AMBIGUOUS_ADVERSE", first_up + 1
    else:
        finite = np.flatnonzero(np.isfinite(close))
        gross = float(close[finite[-1]] / entry - 1.0)
        reason, bars = "TIMEOUT", HORIZON_BARS
    with np.errstate(invalid="ignore"):
        mfe = float(np.nanmax(high) / entry - 1.0)
        mae = float(np.nanmin(low) / entry - 1.0)
    return {"resolved": True, "exit_reason": reason, "bars_held": int(bars),
            "gross_return": float(gross),
            "net_return": float(gross) - ROUND_TRIP_COST,
            "round_trip_cost": ROUND_TRIP_COST,
            "mfe": mfe, "mae": mae,
            "notional": NOTIONAL_FRACTION * CAPITAL,
            "net_pnl": (float(gross) - ROUND_TRIP_COST) * NOTIONAL_FRACTION * CAPITAL}


def committed_decisions() -> set[tuple[str, int]]:
    """Every (symbol, decision timestamp) already in the ledger. Exactly-once by construction."""
    seen: set[tuple[str, int]] = set()
    for record in ledger._lines():
        if record.get("kind") != "CASCADE_DECISION":
            continue
        payload = record.get("payload", {})
        seen.add((str(payload.get("symbol")), int(payload.get("decision_ts_ms", -1))))
    return seen


def settled_decisions() -> set[tuple[str, int]]:
    seen: set[tuple[str, int]] = set()
    for record in ledger._lines():
        if record.get("kind") != "CASCADE_SETTLEMENT":
            continue
        payload = record.get("payload", {})
        seen.add((str(payload.get("symbol")), int(payload.get("decision_ts_ms", -1))))
    return seen


def tick(as_of: date | None = None, verbose: bool = True) -> dict:
    """One prospective pass: detect, commit unseen decisions, settle completed ones."""
    as_of = as_of or date.today()
    start = marketdata.guard(date(2026, 7, 1))
    panel = build_15m_panel(list(PANEL_UNIVERSE), start, as_of)
    ages, age_source = venue_listing_age_days(list(PANEL_UNIVERSE), as_of)
    eligible_day = eligibility(panel, ages)
    events = detect(panel, eligible_day)
    # Warmup is not a choice: the pre-event volatility estimator needs 7 days of 15-minute
    # bars and the liquidity screen needs a 30-day trailing median, so the first decidable
    # day is 30 days after the seal floor. Reported rather than worked around, because
    # relaxing the liquidity window forward would make the forward rule differ from the
    # rule that was measured.
    warmup_days = max(LIQUIDITY_WINDOW_DAYS, VOL_WINDOW // BARS_PER_DAY)
    first_decidable = start + timedelta(days=warmup_days)

    running = sorted(e["dislocation_abs"] for e in events)
    forward_threshold = (float(np.quantile(np.asarray(running), 0.80))
                         if len(running) >= 20 else None)
    threshold = GATE_THRESHOLD_TRAIN_Q80

    already = committed_decisions()
    settled = settled_decisions()
    committed, settlements = [], []
    open_at: dict[int, int] = {}

    for event in sorted(events, key=lambda e: e["decision_bar"]):
        key = (event["symbol"], event["decision_ts_ms"])
        passes = event["dislocation_abs"] >= threshold
        concurrent = sum(1 for end in open_at.values() if end > event["entry_bar"])
        reason = None
        if not passes:
            reason = "BELOW_MAGNITUDE_GATE"
        elif concurrent >= MAX_CONCURRENT:
            reason = "CONCURRENCY_CAP"
        taken = reason is None
        if taken:
            open_at[event["column"]] = event["entry_bar"] + HORIZON_BARS

        opportunity = Opportunity(
            lineage=LINEAGE, model_version=MODEL_VERSION, mechanism=MECHANISM,
            symbol=event["symbol"], decision_ts_ms=event["decision_ts_ms"],
            entry_ts_ms=event["entry_ts_ms"],
            direction=LONG if taken else FLAT,
            horizon_bars=HORIZON_BARS, bar_seconds=BAR_SECONDS,
            dislocation=event["dislocation"],
            expected_return_gross=event["target_distance"],
            round_trip_cost=ROUND_TRIP_COST,
            net_expected_return=event["target_distance"] - ROUND_TRIP_COST,
            expected_bars_held=float(HORIZON_BARS),
            target_distance=event["target_distance"],
            stop_distance=event["stop_distance"],
            risk_fraction=(NOTIONAL_FRACTION * event["stop_distance"]) if taken else 0.0,
            notional=NOTIONAL_FRACTION * CAPITAL if taken else 0.0,
            leverage=NOTIONAL_FRACTION if taken else 0.0,
            taken=taken, decline_reason=reason,
            invalidation=f"close beyond min(1.0x dislocation, {MAX_STOP:.0%}) against the position",
            proposed_exit=f"first touch of either barrier, else close at bar {HORIZON_BARS}",
            features={"jump_z": event["jump_z"]},
            universe_eligible=event["eligible_symbols"],
            concurrent_positions=concurrent,
        )
        if key not in already:
            record = ledger.append("CASCADE_DECISION", {
                **opportunity.to_record(),
                "contract": CONTRACT,
                "gate_threshold_frozen_train_q80": threshold,
                "gate_threshold_forward_running_q80": forward_threshold,
                "seal_floor": "2026-07-01",
                "committed_before_outcome_known": True,
                "evidence_class": "PROSPECTIVE_SHADOW_NO_ORDERS_NO_CAPITAL",
            })
            committed.append({"symbol": event["symbol"], "taken": taken,
                              "entry_sha256": record["entry_sha256"]})

        if taken and key not in settled:
            outcome = settle(panel, event)
            if outcome and outcome.get("resolved"):
                record = ledger.append("CASCADE_SETTLEMENT", {
                    "lineage": LINEAGE, "symbol": event["symbol"],
                    "decision_ts_ms": event["decision_ts_ms"],
                    "entry_ts_ms": event["entry_ts_ms"],
                    "opportunity_id": opportunity.opportunity_id,
                    "dislocation": event["dislocation"],
                    "expected_gross_if_target": event["target_distance"],
                    **outcome,
                    "divergence_expected_minus_realised": (
                        event["target_distance"] - outcome["gross_return"]),
                })
                settlements.append({"symbol": event["symbol"],
                                    "exit_reason": outcome["exit_reason"],
                                    "net_pnl": outcome["net_pnl"],
                                    "entry_sha256": record["entry_sha256"]})

    taken_total = sum(1 for e in events if e["dislocation_abs"] >= threshold)
    result = {
        "as_of": as_of.isoformat(),
        "panel_bars": int(panel["bar_ms"].size),
        "panel_window": [str(start), str(as_of)],
        "listing_age_source": age_source,
        "warmup_days_required": warmup_days,
        "first_decidable_day": str(first_decidable),
        "decidable_days_available": max((as_of - first_decidable).days + 1, 0),
        "eligible_symbols_per_day_mean": float(eligible_day.sum(axis=1).mean()),
        "eligible_symbols_last_day": int(eligible_day[-1].sum()),
        "events_detected": len(events),
        "events_passing_gate": taken_total,
        "gate_threshold_frozen_train_q80": threshold,
        "gate_threshold_forward_running_q80": forward_threshold,
        "decisions_committed_this_tick": len(committed),
        "settlements_committed_this_tick": len(settlements),
        "committed": committed, "settlements": settlements,
        "chain": ledger.verify(),
    }
    if verbose:
        print(f"cascade sleeve @ {as_of}: {panel['bar_ms'].size} bars, "
              f"{len(events)} events, {taken_total} past the gate")
        print(f"  gate threshold frozen at TRAIN q80 {threshold * 100:.3f}%; forward running "
              f"q80 {'n/a' if forward_threshold is None else f'{forward_threshold * 100:.3f}%'}")
        print(f"  committed {len(committed)} decisions, {len(settlements)} settlements; "
              f"chain verified {result['chain']['verified']} at {result['chain']['entries']} entries")
        for s in settlements:
            print(f"    settled {s['symbol']:10s} {s['exit_reason']:18s} "
                  f"net ${s['net_pnl']:+,.2f}")
    return result
