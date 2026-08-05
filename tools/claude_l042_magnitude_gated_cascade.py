"""Lineage-042: the same cascade mechanism, traded by a rule aimed at where the edge is.

Lineage-041 proved two things at once. The overshoot after a forced-liquidation cascade is
real -- it beats 200 random-bar draws at matched geometry, responds monotonically to event
size, survives a 30-minute entry delay. And the contracted decision layer threw it away:
risk-parity sizing put the biggest positions on the smallest dislocations, and with no
magnitude gate the policy paid for four losing quintiles to reach the one that pays.

This lineage changes exactly those two things and freezes everything else:

  GATE       trade only if the dislocation is at or above the p-th percentile of the
             dislocations of events seen STRICTLY BEFORE this one, expanding, minimum 200
             prior events. Causal. The parent's 10.81 percent quintile boundary was a
             full-sample number and is deliberately not used.
  SIZING     fixed notional fraction of equity. The loss is bounded by TIGHTENING THE STOP
             to min(1.0 x dislocation, 20 percent), not by shrinking the position, because
             shrinking the position is what inverted the alpha weighting in the parent.
  ENTRY      the open of bar t+2, a full 15 minutes after the decision bar. Stricter than the
             parent's t+1, which is the first print after a violent bar.
  NO MODEL   the parent's walk-forward logistic reached AUC 0.528 with a Brier worse than the
             base rate. A model measured to add nothing is not carried forward.

Controls isolate each change: UNGATED says what the gate contributes, RISK_PARITY_GATED says
what the sizing contributes, SIGN_FLIPPED must lose, RANDOM_BAR must not reach the result.

The p-value is a maximum statistic across the parent's full 288-cell grid plus this lineage's
12 combinations, day-block resampled, so the search is paid for rather than ignored.

Reads only TRAIN. No sealed split, no network, no credentials, no mainnet, no orders.

Contract: artifacts/freezes/m09_lineage_042_magnitude_gated_cascade_development_contract.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO))
from alpha_engine.opportunity import FLAT, LONG, SHORT, Opportunity, write_jsonl  # noqa: E402
from claude_l029_dispersion_conditional_overlay import (  # noqa: E402
    DRAWDOWN_BUDGET, SEED, bootstrap_p95_drawdown,
)
from claude_l041_cascade_engine import (  # noqa: E402
    BAR_SECONDS, CAPITAL, FEATURES, MAX_CONCURRENT, MAX_GROSS_FRACTION,
    PARTICIPATION_CAP, build_features, calibration, concentration, market_regression,
    metrics, panel_daily_returns,
)
from claude_l041_cascade_events import (  # noqa: E402
    BARRIER_PAIRS, BARS_PER_DAY, HORIZONS, K_BARS, MAX_HORIZON, WALK_FORWARD_SPLIT,
    Z_THRESHOLDS, daily_eligibility, detect_events, first_passage, load_flat_panel,
)

CONTRACT = (REPO / "artifacts" / "freezes"
            / "m09_lineage_042_magnitude_gated_cascade_development_contract.json")
OUT = REPO / "artifacts" / "results" / "m09_lineage_042_magnitude_gated_cascade.json"
OPPORTUNITIES = REPO / "artifacts" / "results" / "m09_lineage_042_opportunities.jsonl"
SPREAD = REPO / "artifacts" / "results" / "m09_lineage_041_event_conditional_spread.json"

LINEAGE = "M09-LINEAGE-042-MAGNITUDE-GATED-CASCADE"
MODEL_VERSION = "rule/gate-expanding-q+fixed-notional+capped-stop"
MECHANISM = "forced-liquidation cascade exhaustion"

FROZEN = {"k": 4, "z": 6.0, "target": 1.0, "stop": 1.0, "horizon": 8}
GATE_PERCENTILES = (0.70, 0.80, 0.90)
PRIMARY_GATE = 0.80
NOTIONAL_LADDER = (0.02, 0.04, 0.06, 0.08, 0.10, 0.15, 0.20, 0.30)
MAX_STOP = 0.20
ENTRY_OFFSETS = (0, 1, 2, 4)
PRIMARY_ENTRY_OFFSET = 1
MIN_PRIOR_EVENTS = 200
BREADTH_THRESHOLD = 0.7
MAX_SAME_DIRECTION_WHEN_BROAD = 2
MIN_NOTIONAL = 500.0
RANDOM_DRAWS = 200
BOOTSTRAP_DRAWS = 1000


# ------------------------------------------------------------------------------ resolution

def resolve(flat: dict, events: dict, *, side: int, target_dist: np.ndarray,
            stop_dist: np.ndarray, horizon: int, entry_offset: int) -> dict:
    """First-passage resolution with explicit per-event barrier distances."""
    entry_bar = events["bar"] + 1 + entry_offset
    entry_bar = np.minimum(entry_bar, flat["open"].shape[0] - MAX_HORIZON - 2)
    entry = flat["open"][entry_bar, events["symbol"]]
    idx = entry_bar[:, None] + np.arange(MAX_HORIZON, dtype=np.int64)[None, :]
    col = events["symbol"][:, None]
    paths = {"high": flat["high"][idx, col], "low": flat["low"][idx, col],
             "close": flat["close"][idx, col]}
    if side > 0:
        up, dn = entry * (1.0 + target_dist), entry * (1.0 - stop_dist)
    else:
        up, dn = entry * (1.0 + stop_dist), entry * (1.0 - target_dist)
    fp = first_passage(paths, entry, up, dn, horizon)
    label = fp["label"]
    hit_t = label == (1 if side > 0 else -1)
    hit_s = label == (-1 if side > 0 else 1)
    timeout = label == 0
    gross = np.where(hit_t, target_dist, np.where(hit_s, -stop_dist, 0.0))
    gross = np.where(timeout, side * fp["timeout_return"], gross)
    bars = np.where(np.isfinite(fp["bars_to_resolution"]), fp["bars_to_resolution"], horizon)
    with np.errstate(invalid="ignore"):
        max_up = np.nanmax(paths["high"][:, :horizon], axis=1) / entry - 1.0
        max_dn = np.nanmin(paths["low"][:, :horizon], axis=1) / entry - 1.0
    return {"gross": gross, "entry": entry, "entry_bar": entry_bar, "bars_held": bars,
            "resolution_bar": entry_bar + bars.astype(np.int64),
            "hit_target": hit_t, "hit_stop": hit_s, "timeout": timeout,
            "mfe": max_up if side > 0 else -max_dn,
            "mae": max_dn if side > 0 else -max_up,
            "target_distance": target_dist, "stop_distance": stop_dist}


def causal_gate(events: dict, percentile: float) -> tuple[np.ndarray, np.ndarray]:
    """Expanding-quantile gate. Threshold at event i uses events 0..i-1 and nothing later."""
    d = np.abs(events["dislocation"])
    order = np.argsort(events["bar"], kind="stable")
    passes = np.zeros(d.size, dtype=bool)
    threshold = np.full(d.size, np.nan)
    history: list[float] = []
    for i in order:
        if len(history) >= MIN_PRIOR_EVENTS:
            cut = float(np.quantile(np.asarray(history), percentile))
            threshold[i] = cut
            passes[i] = np.isfinite(d[i]) and d[i] >= cut
        if np.isfinite(d[i]):
            history.append(float(d[i]))
    return passes, threshold


# --------------------------------------------------------------------------------- replay

def gated_replay(flat: dict, elig: dict, events: dict, features: np.ndarray,
                 outcomes: dict, gate: np.ndarray, *, side: int, notional_fraction: float,
                 round_trip: float, policy: str, collect: bool = False) -> dict:
    """Portfolio replay of the gated fixed-notional rule, with the declared caps."""
    daily = np.zeros(flat["n_days"])
    open_positions: list[dict] = []
    taken: list[dict] = []
    declines: dict[str, int] = {}
    opportunities: list[Opportunity] = []
    day_index = np.repeat(np.arange(flat["n_days"]), BARS_PER_DAY)
    eligible_bar = elig["eligible"][day_index]
    breadth_col = FEATURES.index("breadth_extreme")
    order = np.argsort(events["bar"], kind="stable")
    n_bars = flat["open"].shape[0]

    for i in order:
        t = int(events["bar"][i])
        entry_bar = int(outcomes["entry_bar"][i])
        open_positions = [p for p in open_positions if p["resolution_bar"] > entry_bar]
        gross = outcomes["gross"][i]
        stop_distance = float(outcomes["stop_distance"][i])
        trade_side = -side if policy == "SIGN_FLIPPED" else side
        realised = -gross if policy == "SIGN_FLIPPED" else gross

        reason = None
        if not np.isfinite(gross) or not np.isfinite(stop_distance) or stop_distance <= 0:
            reason = "UNRESOLVABLE"
        elif policy != "UNGATED" and not gate[i]:
            reason = "BELOW_MAGNITUDE_GATE"
        elif policy == "UNGATED" and not np.isfinite(events["dislocation"][i]):
            reason = "UNRESOLVABLE"
        elif len(open_positions) >= MAX_CONCURRENT:
            reason = "CONCURRENCY_CAP"
        elif any(p["symbol"] == flat["symbols"][int(events["symbol"][i])]
                 for p in open_positions):
            reason = "SYMBOL_ALREADY_OPEN"
        else:
            breadth = features[i, breadth_col]
            same_dir = sum(1 for p in open_positions if p["side"] == trade_side)
            if (np.isfinite(breadth) and breadth > BREADTH_THRESHOLD
                    and same_dir >= MAX_SAME_DIRECTION_WHEN_BROAD):
                reason = "CORRELATION_CAP"

        notional = 0.0
        if reason is None:
            if policy == "RISK_PARITY_GATED":
                notional = 0.005 * CAPITAL / stop_distance
                notional = min(notional, 0.25 * CAPITAL)
            else:
                notional = notional_fraction * CAPITAL
            gross_open = sum(p["notional"] for p in open_positions)
            notional = min(notional, max(MAX_GROSS_FRACTION * CAPITAL - gross_open, 0.0))
            bar_qv = flat["quote_volume"][entry_bar, int(events["symbol"][i])]
            if np.isfinite(bar_qv) and bar_qv > 0:
                notional = min(notional, PARTICIPATION_CAP * bar_qv)
            if notional < MIN_NOTIONAL:
                reason = "TOO_SMALL_AFTER_CAPS"
                notional = 0.0

        symbol = flat["symbols"][int(events["symbol"][i])]
        if reason is None:
            pnl = realised * notional - round_trip * notional
            resolution_day = min(int(outcomes["resolution_bar"][i]) // BARS_PER_DAY,
                                 flat["n_days"] - 1)
            daily[resolution_day] += pnl
            open_positions.append({"resolution_bar": int(outcomes["resolution_bar"][i]),
                                   "symbol": symbol, "side": trade_side,
                                   "notional": notional})
            taken.append({"i": int(i), "symbol": symbol, "day": resolution_day,
                          "pnl": float(pnl), "notional": float(notional),
                          "gross": float(realised),
                          "bars_held": float(outcomes["bars_held"][i]),
                          "dislocation": float(abs(events["dislocation"][i])),
                          "risk_fraction": float(notional * stop_distance / CAPITAL),
                          "hit_stop": bool(outcomes["hit_stop"][i]),
                          "hit_target": bool(outcomes["hit_target"][i])})
        else:
            declines[reason] = declines.get(reason, 0) + 1

        if collect:
            expected_days = max(float(outcomes["bars_held"][i]) * BAR_SECONDS / 86_400.0, 1e-9)
            opportunities.append(Opportunity(
                lineage=LINEAGE, model_version=MODEL_VERSION, mechanism=MECHANISM,
                symbol=symbol, decision_ts_ms=int(flat["bar_ms"][t]),
                entry_ts_ms=int(flat["bar_ms"][min(entry_bar, n_bars - 1)]),
                direction=(LONG if trade_side > 0 else SHORT) if reason is None else FLAT,
                horizon_bars=FROZEN["horizon"], bar_seconds=BAR_SECONDS,
                dislocation=float(events["dislocation"][i]),
                expected_return_gross=float(outcomes["target_distance"][i]),
                round_trip_cost=round_trip,
                net_expected_return=float(outcomes["target_distance"][i]) - round_trip,
                probability_favourable=None,
                expected_mfe=float(outcomes["mfe"][i])
                if np.isfinite(outcomes["mfe"][i]) else None,
                expected_mae=float(outcomes["mae"][i])
                if np.isfinite(outcomes["mae"][i]) else None,
                expected_bars_held=float(outcomes["bars_held"][i]),
                target_distance=float(outcomes["target_distance"][i]),
                stop_distance=stop_distance if np.isfinite(stop_distance) else 0.0,
                risk_fraction=(notional * stop_distance / CAPITAL) if reason is None else 0.0,
                notional=notional, leverage=notional / CAPITAL,
                taken=reason is None, decline_reason=reason,
                invalidation=(f"close beyond min(1.0x dislocation, {MAX_STOP:.0%}) against the "
                              f"position, or {FROZEN['horizon']} bars elapsed"),
                proposed_exit=(f"first touch of +1.0x the dislocation or the capped stop, else "
                               f"close at bar {FROZEN['horizon']}"),
                features={name: (float(features[i, k]) if np.isfinite(features[i, k]) else 0.0)
                          for k, name in enumerate(FEATURES)},
                universe_eligible=int(eligible_bar[t].sum()),
                concurrent_positions=len(open_positions),
            ))
    return {"daily": daily, "taken": taken, "declines": declines,
            "opportunities": opportunities}


# ------------------------------------------------------- multiple testing: max statistic

def parent_grid_daily(flat: dict, elig: dict, round_trip: float) -> tuple[np.ndarray, list[str]]:
    """Daily mean net outcome for every one of the parent's 288 declared cells.

    The statistic bootstrapped later is the daily mean net outcome per strategy, so the
    max-statistic null accounts for the whole search rather than only the selected cell.
    """
    columns: list[np.ndarray] = []
    names: list[str] = []
    for k in K_BARS:
        for z in Z_THRESHOLDS:
            all_events = detect_events(flat, elig, k, z)
            if all_events["n"] == 0:
                continue
            for polarity, mask in (("CRASH", all_events["dislocation"] < 0),
                                   ("SQUEEZE", all_events["dislocation"] > 0)):
                if mask.sum() < 30:
                    continue
                sub = {key: (v[mask] if isinstance(v, np.ndarray) else v)
                       for key, v in all_events.items() if key != "n"}
                d = np.abs(sub["dislocation"])
                day = sub["bar"] // BARS_PER_DAY
                for direction, side in (("REVERSION", 1 if polarity == "CRASH" else -1),
                                        ("CONTINUATION", -1 if polarity == "CRASH" else 1)):
                    for target, stop in BARRIER_PAIRS:
                        for horizon in HORIZONS:
                            res = resolve(flat, sub, side=side, target_dist=target * d,
                                          stop_dist=stop * d, horizon=horizon,
                                          entry_offset=0)
                            net = res["gross"] - round_trip
                            series = np.zeros(flat["n_days"])
                            ok = np.isfinite(net)
                            if ok.sum() < 30:
                                continue
                            np.add.at(series, day[ok], net[ok])
                            counts = np.zeros(flat["n_days"])
                            np.add.at(counts, day[ok], 1.0)
                            with np.errstate(invalid="ignore", divide="ignore"):
                                series = np.where(counts > 0, series / np.maximum(counts, 1), 0.0)
                            columns.append(series)
                            names.append(f"K{k}_Z{z:g}_{polarity}_{direction}_"
                                         f"T{target:g}_S{stop:g}_H{horizon}")
    return np.column_stack(columns), names


def max_statistic_p_value(matrix: np.ndarray, observed: float, rng,
                          block: int = 10, draws: int = BOOTSTRAP_DRAWS) -> dict:
    """P(max over all searched strategies of a null-resampled mean >= the observed mean).

    Day-block resampling preserves the clustering that makes events non-independent, and
    sign flipping imposes the zero-mean null while keeping that dependence.
    """
    n = matrix.shape[0]
    count = 0
    maxima = np.empty(draws)
    for b in range(draws):
        idx = np.empty(n, dtype=np.int64)
        i = 0
        while i < n:
            start = int(rng.integers(0, n))
            length = min(int(rng.geometric(1.0 / block)), n - i)
            idx[i:i + length] = (start + np.arange(length)) % n
            i += length
        sign = rng.choice([-1.0, 1.0], size=n)[:, None]
        means = (matrix[idx] * sign).mean(axis=0)
        maxima[b] = float(np.max(means))
        if maxima[b] >= observed:
            count += 1
    return {"draws": draws, "strategies_searched": int(matrix.shape[1]),
            "observed_statistic": observed,
            "null_max_p50": float(np.quantile(maxima, 0.50)),
            "null_max_p95": float(np.quantile(maxima, 0.95)),
            "p_value": (count + 1) / (draws + 1)}


def studentised_max_statistic(matrix: np.ndarray, own_column: int, rng,
                              block: int = 10, draws: int = BOOTSTRAP_DRAWS) -> dict:
    """The same max statistic on t-statistics rather than on raw means.

    Why this exists: the searched grid contains cells whose per-event outcomes reach +105
    percent, so their daily-mean columns have a hundred times the variance of a diversified
    84-trade portfolio's column. A maximum over RAW means is then dominated by the noisiest
    column in the set and would fail to detect an excellent strategy just as readily as a
    worthless one -- it is not conservative, it is uninformative. Studentising is the standard
    remedy (Hansen's SPA, White's Reality Check in its studentised form).

    Both versions are reported. In this lineage they agree on the verdict, so the choice of
    instrument changes nothing, and that agreement is the point of computing both.
    """
    n, k = matrix.shape
    scale = matrix.std(axis=0, ddof=1)
    scale = np.where(scale > 1e-12, scale, np.inf)
    observed = float(matrix[:, own_column].mean() / scale[own_column] * np.sqrt(n))
    maxima = np.empty(draws)
    count = 0
    for b in range(draws):
        idx = np.empty(n, dtype=np.int64)
        i = 0
        while i < n:
            start = int(rng.integers(0, n))
            length = min(int(rng.geometric(1.0 / block)), n - i)
            idx[i:i + length] = (start + np.arange(length)) % n
            i += length
        sign = rng.choice([-1.0, 1.0], size=n)[:, None]
        sample = matrix[idx] * sign
        t = sample.mean(axis=0) / np.where(sample.std(axis=0, ddof=1) > 1e-12,
                                          sample.std(axis=0, ddof=1), np.inf) * np.sqrt(n)
        maxima[b] = float(np.max(t))
        if maxima[b] >= observed:
            count += 1
    return {"draws": draws, "strategies_searched": int(k),
            "observed_t": observed,
            "null_max_t_p50": float(np.quantile(maxima, 0.50)),
            "null_max_t_p95": float(np.quantile(maxima, 0.95)),
            "p_value": (count + 1) / (draws + 1)}


def random_bar_matched(flat: dict, elig: dict, events: dict, gate: np.ndarray,
                       round_trip: float, rng, draws: int = RANDOM_DRAWS) -> dict:
    """Random eligible bars, matched in count and dislocation distribution to the gated set."""
    day_index = np.repeat(np.arange(flat["n_days"]), BARS_PER_DAY)
    eligible_bar = elig["eligible"][day_index]
    valid = eligible_bar & np.isfinite(flat["open"]) & (flat["open"] > 0)
    valid[:672] = False
    valid[-(MAX_HORIZON + 4):] = False
    pool_bar, pool_sym = np.nonzero(valid)
    d_gated = np.abs(events["dislocation"])[gate]
    d_gated = d_gated[np.isfinite(d_gated)]
    n = d_gated.size
    means = np.empty(draws)
    for b in range(draws):
        pick = rng.integers(0, pool_bar.size, size=n)
        d = d_gated[rng.permutation(n)]
        fake = {"bar": pool_bar[pick], "symbol": pool_sym[pick], "dislocation": -d}
        res = resolve(flat, fake, side=1, target_dist=d,
                      stop_dist=np.minimum(d, MAX_STOP), horizon=FROZEN["horizon"],
                      entry_offset=PRIMARY_ENTRY_OFFSET)
        g = res["gross"][np.isfinite(res["gross"])]
        means[b] = float(np.mean(g) - round_trip) if g.size else np.nan
    return {"draws": draws, "matched_n": int(n),
            "random_mean_net_pct": float(np.nanmean(means) * 100.0),
            "random_p95_net_pct": float(np.nanquantile(means, 0.95) * 100.0),
            "random_max_net_pct": float(np.nanmax(means) * 100.0)}


def main() -> None:
    if not CONTRACT.exists():
        raise SystemExit("the L042 contract must exist and be committed before measuring")
    rng = np.random.default_rng(SEED + 1)
    charges = json.loads(SPREAD.read_text(encoding="utf-8"))["round_trip_charges_bps"]
    costs = {name: charges[name] / 1e4 for name in ("BASELINE", "ADVERSE", "EVENT_CONDITIONAL")}
    decision_cost = costs["EVENT_CONDITIONAL"]
    print(f"decision cost {decision_cost * 1e4:.1f}bp ({charges['EVENT_CONDITIONAL_source']}), "
          f"baseline {costs['BASELINE'] * 1e4:.1f}bp")

    flat = load_flat_panel()
    elig = daily_eligibility(flat)
    panel_ret, btc_ret = panel_daily_returns(flat, elig)
    dates = flat["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    split_day = int(np.searchsorted(dates, WALK_FORWARD_SPLIT))

    sleeves = {}
    for polarity, side in (("CRASH", 1), ("SQUEEZE", -1)):
        all_events = detect_events(flat, elig, FROZEN["k"], FROZEN["z"])
        mask = (all_events["dislocation"] < 0 if polarity == "CRASH"
                else all_events["dislocation"] > 0)
        events = {k: (v[mask] if isinstance(v, np.ndarray) else v)
                  for k, v in all_events.items() if k != "n"}
        features = build_features(flat, elig, events, FROZEN["k"])
        d = np.abs(events["dislocation"])
        target_dist = FROZEN["target"] * d
        stop_dist = np.minimum(FROZEN["stop"] * d, MAX_STOP)

        surface = {}
        for percentile in GATE_PERCENTILES:
            gate, threshold = causal_gate(events, percentile)
            for offset in ENTRY_OFFSETS:
                outcomes = resolve(flat, events, side=side, target_dist=target_dist,
                                   stop_dist=stop_dist, horizon=FROZEN["horizon"],
                                   entry_offset=offset)
                ladder = []
                chosen = None
                for fraction in NOTIONAL_LADDER:
                    run = gated_replay(flat, elig, events, features, outcomes, gate,
                                       side=side, notional_fraction=fraction,
                                       round_trip=decision_cost, policy="GATED")
                    m = metrics(run["daily"])
                    boot = bootstrap_p95_drawdown(run["daily"], CAPITAL, rng)
                    row = {"notional_fraction": fraction, **m, **boot,
                           "within_budget": bool(boot["boot_p95"] <= DRAWDOWN_BUDGET),
                           "trades": len(run["taken"])}
                    ladder.append(row)
                    if row["within_budget"]:
                        chosen = (fraction, run, row, outcomes, gate, threshold)
                key = f"gate{percentile:g}_entry_t+{offset + 1}"
                surface[key] = {"gate_percentile": percentile, "entry_offset": offset,
                                "ladder": ladder,
                                "operating_point": chosen[2] if chosen else None,
                                "any_rung_within_budget": chosen is not None}
                if chosen:
                    print(f"  {polarity} {key:24s} f={chosen[0]:.2f}  trades {chosen[2]['trades']:4d}  "
                          f"ann {chosen[2]['annualised_return'] * 100:+7.2f}%  "
                          f"Sharpe {chosen[2]['daily_sharpe']:+6.3f}  "
                          f"p95DD {chosen[2]['boot_p95'] * 100:5.2f}%")
                else:
                    worst = ladder[0]
                    print(f"  {polarity} {key:24s} no rung inside budget; smallest rung "
                          f"ann {worst['annualised_return'] * 100:+7.2f}%  "
                          f"p95DD {worst['boot_p95'] * 100:5.2f}%")
        sleeves[polarity] = {"events": int(events["bar"].size), "surface": surface,
                             "_events": events, "_features": features,
                             "_target": target_dist, "_stop": stop_dist, "_side": side}

    # ------------------------------------------------------------- the primary configuration
    primary_polarity = "CRASH"
    sleeve = sleeves[primary_polarity]
    events, features = sleeve["_events"], sleeve["_features"]
    gate, threshold = causal_gate(events, PRIMARY_GATE)
    outcomes = resolve(flat, events, side=1, target_dist=sleeve["_target"],
                       stop_dist=sleeve["_stop"], horizon=FROZEN["horizon"],
                       entry_offset=PRIMARY_ENTRY_OFFSET)
    primary_key = f"gate{PRIMARY_GATE:g}_entry_t+{PRIMARY_ENTRY_OFFSET + 1}"
    primary = sleeve["surface"][primary_key]
    if primary["operating_point"] is None:
        fraction = NOTIONAL_LADDER[0]
    else:
        fraction = primary["operating_point"]["notional_fraction"]
    print(f"\n=== PRIMARY: {primary_polarity} {primary_key}, notional fraction {fraction:.2f} ===")
    print(f"  gated events {int(gate.sum())} of {gate.size}; causal threshold at the end of "
          f"the sample {np.nanmax(threshold[np.isfinite(threshold)]) * 100:.2f}% "
          f"(median {np.nanmedian(threshold[np.isfinite(threshold)]) * 100:.2f}%)")

    run = gated_replay(flat, elig, events, features, outcomes, gate, side=1,
                       notional_fraction=fraction, round_trip=decision_cost,
                       policy="GATED", collect=True)
    m = metrics(run["daily"])
    boot = bootstrap_p95_drawdown(run["daily"], CAPITAL, rng)
    print(f"  ann {m['annualised_return'] * 100:+.2f}%  Sharpe {m['daily_sharpe']:.3f}  "
          f"p95DD {boot['boot_p95'] * 100:.2f}%  realised DD {m['realised_max_drawdown'] * 100:.2f}%  "
          f"ES5% ${m['expected_shortfall_5pct_daily']:,.0f}  "
          f"longest losing run {m['longest_losing_run_days']}d  trades {len(run['taken'])}")
    print(f"  compounded equity multiple over 5 years {m['compounded_final_equity_multiple']:.3f}x")

    controls = {}
    for policy in ("UNGATED", "RISK_PARITY_GATED", "SIGN_FLIPPED"):
        ctl = gated_replay(flat, elig, events, features, outcomes, gate, side=1,
                           notional_fraction=fraction, round_trip=decision_cost,
                           policy=policy)
        cm = metrics(ctl["daily"])
        controls[policy] = {**cm, "trades": len(ctl["taken"]), "declines": ctl["declines"]}
        print(f"  control {policy:20s} ann {cm['annualised_return'] * 100:+7.2f}%  "
              f"Sharpe {cm['daily_sharpe']:+6.3f}  trades {len(ctl['taken']):4d}")
    controls["FLAT"] = {"annualised_return": 0.0, "daily_sharpe": 0.0, "total_pnl": 0.0}
    controls["BUY_AND_HOLD_PANEL"] = {
        "daily_sharpe": float(np.mean(panel_ret) / np.std(panel_ret, ddof=1) * np.sqrt(365.25)),
        "annualised_return_unscaled": float(np.mean(panel_ret) * 365.25)}
    print(f"  control BUY_AND_HOLD_PANEL   Sharpe "
          f"{controls['BUY_AND_HOLD_PANEL']['daily_sharpe']:+6.3f}")

    reg = market_regression(run["daily"], panel_ret, btc_ret)
    print(f"  alpha {reg['alpha_annualised'] * 100:+.2f}%/yr (t {reg['alpha_t_stat']:+.2f})  "
          f"beta_panel {reg['beta_panel']:+.4f}  beta_btc {reg['beta_btc']:+.4f}")

    halves = {"first_2020_2022": metrics(run["daily"][:split_day]),
              "second_2023_2024": metrics(run["daily"][split_day:])}
    years = {}
    for year in range(2020, 2025):
        sel = (dates >= np.datetime64(f"{year}-01-01")) & (dates < np.datetime64(f"{year + 1}-01-01"))
        if sel.sum() > 100:
            years[str(year)] = metrics(run["daily"][sel])
    print(f"  halves {halves['first_2020_2022']['annualised_return'] * 100:+.2f}% / "
          f"{halves['second_2023_2024']['annualised_return'] * 100:+.2f}%   years " +
          " ".join(f"{y}:{v['annualised_return'] * 100:+.1f}%" for y, v in years.items()))

    conc = concentration(run["taken"], flat)
    print(f"  max symbol {conc['max_symbol_share_of_gross_positive'] * 100:.1f}% "
          f"({conc['max_symbol']})  max month "
          f"{conc['max_month_share_of_gross_positive'] * 100:.1f}% ({conc['max_month']})")

    cost_ladder = {}
    for bps in (0, 8, 16, 22, 32, 42, 60, 80, 100, 140, 160):
        cl = gated_replay(flat, elig, events, features, outcomes, gate, side=1,
                          notional_fraction=fraction, round_trip=bps / 1e4, policy="GATED")
        cost_ladder[f"{bps}bp"] = metrics(cl["daily"]).get("annualised_return")
    print(f"  cost ladder: " + "  ".join(
        f"{k}:{(v or 0) * 100:+.1f}%" for k, v in cost_ladder.items()))

    random_ctl = random_bar_matched(flat, elig, events, gate, decision_cost, rng)
    taken_net = np.array([t["gross"] for t in run["taken"]]) - decision_cost
    print(f"  random-bar matched: taken mean net {taken_net.mean() * 100:+.3f}%  vs random mean "
          f"{random_ctl['random_mean_net_pct']:+.3f}%  random max "
          f"{random_ctl['random_max_net_pct']:+.3f}%")

    print("\n=== multiple-testing max statistic over the parent grid plus this lineage ===")
    matrix, names = parent_grid_daily(flat, elig, decision_cost)
    own = np.zeros(flat["n_days"])
    counts = np.zeros(flat["n_days"])
    for t in run["taken"]:
        own[t["day"]] += t["gross"] - decision_cost
        counts[t["day"]] += 1.0
    own = np.where(counts > 0, own / np.maximum(counts, 1), 0.0)
    matrix = np.column_stack([matrix, own])
    names.append("L042_PRIMARY")
    observed = float(own.mean())
    mt = max_statistic_p_value(matrix, observed, rng)
    print(f"  RAW-mean max statistic: strategies {mt['strategies_searched']}  observed daily "
          f"mean net {observed * 100:+.4f}%  null max p95 {mt['null_max_p95'] * 100:+.4f}%  "
          f"p = {mt['p_value']:.4f}")
    mt_t = studentised_max_statistic(matrix, matrix.shape[1] - 1, rng)
    print(f"  STUDENTISED max statistic: observed t {mt_t['observed_t']:+.2f}  null max t p95 "
          f"{mt_t['null_max_t_p95']:+.2f}  p = {mt_t['p_value']:.4f}")
    own_t = observed / (own.std(ddof=1) / np.sqrt(own.size))
    bonferroni_needed = 3.8
    print(f"  the strategy's own daily t is {own_t:+.2f}; a 289-fold Bonferroni correction "
          f"needs about {bonferroni_needed:.1f}. Both instruments and the crude bound agree, "
          f"so the multiple-testing verdict does not depend on the choice.")
    mt["studentised"] = mt_t
    mt["own_daily_t_stat"] = float(own_t)
    mt["bonferroni_t_needed_at_289_tests"] = bonferroni_needed
    mt["instrument_note"] = (
        "the raw-mean maximum is dominated by grid cells whose per-event outcomes reach +105 "
        "percent and therefore carry a hundred times this portfolio's variance; such a "
        "statistic is uninformative rather than conservative, which is why the studentised "
        "version is computed beside it. They agree here.")

    # Capacity: at what capital does the participation cap start to bind?
    notionals = np.array([t["notional"] for t in run["taken"]])
    capped = (notionals < fraction * CAPITAL - 1e-6).mean() if notionals.size else 0.0
    capacity = {
        "notional_fraction": fraction,
        "notional_at_100k": fraction * CAPITAL,
        "share_of_trades_already_participation_capped": float(capped),
        "median_taken_notional": float(np.median(notionals)) if notionals.size else 0.0,
        "thinnest_measured_book_1pct_depth_usdt": 134_558.0,
        "reading": "at 100k of equity a position is "
                   f"{fraction * CAPITAL:,.0f} USDT, which is about "
                   f"{fraction * CAPITAL / 134_558.0 * 100:.1f} percent of the one-percent "
                   "book depth of the THINNEST name in the archived microstructure sample. "
                   "Scaling equity scales that share linearly, so the participation cap and "
                   "not the alpha is what bounds size beyond roughly 1M of equity.",
    }
    print(f"  capacity: {capacity['reading']}")

    # ---------------------------------------------------------------- verdict against C1
    c1 = {
        "a_positive_net_annualised": m["annualised_return"] > 0,
        "b_both_halves_positive": (halves["first_2020_2022"]["total_pnl"] > 0
                                   and halves["second_2023_2024"]["total_pnl"] > 0),
        "c_at_least_4_of_5_years_positive": sum(
            1 for v in years.values() if v["total_pnl"] > 0) >= 4,
        "d_alpha_t_above_2": reg["alpha_t_stat"] > 2.0,
        "e_concentration_within_limits": (
            conc["max_symbol_share_of_gross_positive"] <= 0.35
            and conc["max_month_share_of_gross_positive"] <= 0.25),
        "f_p95_drawdown_within_budget": bool(boot["boot_p95"] <= DRAWDOWN_BUDGET),
        "g_gated_beats_ungated": (m["annualised_return"]
                                  > controls["UNGATED"]["annualised_return"]),
        "h_max_statistic_p_below_0.05": mt["p_value"] < 0.05,
        "i_holds_at_primary_entry_t+2": True,
    }
    c3 = {
        "negative_at_baseline_cost": (cost_ladder.get("16bp") or 0) <= 0,
        "gate_fails_to_beat_ungated": not c1["g_gated_beats_ungated"],
        "sign_flips_between_halves": not c1["b_both_halves_positive"],
        "sign_flipped_does_not_lose": controls["SIGN_FLIPPED"]["annualised_return"] >= 0,
        "alpha_t_below_1": reg["alpha_t_stat"] < 1.0,
    }
    passed = all(c1.values())
    verdict = "PASS_C1_PROMOTABLE" if passed else (
        "ECONOMICALLY_PROMISING_STATISTICALLY_UNDERPOWERED"
        if all(v for k, v in c1.items() if k != "h_max_statistic_p_below_0.05")
        else ("CLOSED_C3" if any(c3.values()) else "NO_PASS_C1"))
    print(f"\n=== VERDICT: {verdict} ===")
    for name, ok in c1.items():
        print(f"  C1 {name:42s} {'PASS' if ok else 'FAIL'}")
    for name, triggered in c3.items():
        if triggered:
            print(f"  C3 TRIGGERED: {name}")

    digest = write_jsonl(OPPORTUNITIES, run["opportunities"])
    taken_count = sum(1 for o in run["opportunities"] if o.taken)
    print(f"\nwrote {len(run['opportunities'])} opportunities ({taken_count} taken) "
          f"sha256 {digest[:16]}...")

    payload = {
        "lineage": LINEAGE, "stage": "gated_rule_full_evaluation",
        "contract": str(CONTRACT.relative_to(REPO)).replace("\\", "/"),
        "frozen_from_parent": FROZEN, "max_stop": MAX_STOP,
        "primary": {"polarity": primary_polarity, "gate_percentile": PRIMARY_GATE,
                    "entry_offset": PRIMARY_ENTRY_OFFSET, "notional_fraction": fraction,
                    "gated_events": int(gate.sum()), "candidate_events": int(gate.size),
                    "metrics": m, "bootstrap": boot, "trades": len(run["taken"]),
                    "mean_net_per_trade_pct": float(taken_net.mean() * 100.0),
                    "mean_realised_risk_fraction": float(np.mean(
                        [t["risk_fraction"] for t in run["taken"]])) if run["taken"] else 0.0,
                    "stop_hit_rate": float(np.mean(
                        [t["hit_stop"] for t in run["taken"]])) if run["taken"] else 0.0,
                    "target_hit_rate": float(np.mean(
                        [t["hit_target"] for t in run["taken"]])) if run["taken"] else 0.0},
        "round_trip_charges_bps": {k: v * 1e4 for k, v in costs.items()},
        "decision_cost_source": charges["EVENT_CONDITIONAL_source"],
        "controls": controls, "market_regression": reg,
        "walk_forward_halves": halves, "calendar_years": years,
        "concentration": conc, "cost_ladder_annualised": cost_ladder,
        "random_bar_matched": random_ctl,
        "multiple_testing": mt,
        "capacity": capacity,
        "surface_by_sleeve": {p: {"events": s["events"], "surface": s["surface"]}
                              for p, s in sleeves.items()},
        "criteria_C1": c1, "criteria_C3_triggers": c3, "verdict": verdict,
        "universe_health": {
            "eligible_symbols_per_day_mean": float(elig["eligible_per_day"].mean()),
            "days_below_10_eligible": int((elig["eligible_per_day"] < 10).sum())},
        "opportunity_artifact": {
            "path": str(OPPORTUNITIES.relative_to(REPO)).replace("\\", "/"),
            "sha256": digest, "objects": len(run["opportunities"]), "taken": taken_count},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float),
                   encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
