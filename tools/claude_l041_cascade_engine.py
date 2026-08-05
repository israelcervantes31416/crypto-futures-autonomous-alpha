"""Lineage-041 stage 2: the first vertical economic route of the Crypto Opportunity Engine.

Signal to decision to intent to attribution, on one mechanism, end to end:

    eligible universe -> cascade event -> features -> walk-forward expectancy
      -> FLAT/LONG/SHORT -> size and stop -> cost and risk filter -> Opportunity
      -> portfolio replay with concurrency and correlation caps -> daily PnL
      -> controls, market regression, bootstrap, attribution

The configuration is the one the contract's selection rule chose on the FIRST walk-forward
half only, with no discretion applied afterwards: K=4 bars, Z=6 sigma, CRASH polarity,
REVERSION direction, target and stop both 1.0 x the dislocation, horizon 8 bars.

One declared deviation from the contract, stated because it changes the model's form. The
contract writes expectancy as

    E = P(target first)*target - P(stop first)*stop + P(timeout)*E[timeout return] - cost

At the selected cell the target binds in 3.4 percent of events and the stop in a similar
share, so more than 90 percent of the weight sits on the timeout term. Estimating the two
probabilities conditionally and E[timeout return] as a constant would produce an expectancy
that barely varies across events and therefore cannot discriminate. The decomposition is
kept but the timeout term is estimated CONDITIONALLY, by ridge regression on the same
features, which is what makes the formula usable. The probabilities are still fitted and
still reported, and the calibration criterion C1(f) is judged on P(outcome favourable),
which is the economically meaningful classifier at this cell.

Reads only TRAIN. No sealed split, no network, no credentials, no mainnet, no orders.

Contract: artifacts/freezes/m09_lineage_041_cascade_reversion_development_contract.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO))
from alpha_engine.opportunity import (  # noqa: E402
    FLAT, LONG, SHORT, Opportunity, write_jsonl,
)
from claude_l029_dispersion_conditional_overlay import (  # noqa: E402
    DRAWDOWN_BUDGET, SEED, bootstrap_p95_drawdown,
)
from claude_l041_cascade_events import (  # noqa: E402
    BARS_PER_DAY, MAX_HORIZON, WALK_FORWARD_SPLIT, daily_eligibility, detect_events,
    first_passage, load_flat_panel,
)

OUT = REPO / "artifacts" / "results" / "m09_lineage_041_cascade_engine.json"
OPPORTUNITIES = REPO / "artifacts" / "results" / "m09_lineage_041_opportunities.jsonl"
SPREAD = REPO / "artifacts" / "results" / "m09_lineage_041_event_conditional_spread.json"

LINEAGE = "M09-LINEAGE-041-CASCADE-REVERSION"
MODEL_VERSION = "ridge-l2-10.0+logistic-l2-5.0/wf21d"
MECHANISM = "forced-liquidation cascade exhaustion"

# The cell the declared rule selected on the first half. Not revisited.
CELL = {"k": 4, "z": 6.0, "polarity": "CRASH", "direction": "REVERSION",
        "trade_side": 1, "target": 1.0, "stop": 1.0, "horizon": 8}

CAPITAL = 100_000.0
BAR_SECONDS = 900
RIDGE_L2 = 10.0                 # single declared value on standardised features, not searched
LOGIT_L2 = 5.0                  # inherited from Lineage-033, not searched
REFIT_EVERY_DAYS = 21
MIN_TRAIN_EVENTS = 250
TRAIN_GAP_BARS = BARS_PER_DAY   # one full day between the last training label and a forecast

RISK_LADDER = [0.0025, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.10]
MAX_CONCURRENT = 6
MAX_SYMBOL_FRACTION = 0.25
MAX_GROSS_FRACTION = 1.0
BREADTH_CORRELATION_THRESHOLD = 0.7
MAX_SAME_DIRECTION_WHEN_BROAD = 2
PARTICIPATION_CAP = 0.02
MIN_NOTIONAL = 500.0
MIN_NET_PER_DAY_BPS = 2.0
RANDOM_DRAWS = 200

FEATURES = [
    "jump_z", "abs_jump_z", "ofi_event", "ofi_trail", "ofi_diff", "volume_shock",
    "count_shock", "ticket_shock", "breadth_extreme", "breadth_same_sign", "xs_rank",
    "ret_96_z", "ret_672_z", "rv_expansion", "close_loc", "tod_sin", "tod_cos",
    "dow_sin", "dow_cos",
]

# DECLARED DEFECT REPAIR, found by measurement and recorded rather than quietly fixed.
# The contract declared breadth as "the fraction of eligible symbols whose same-window return
# has the same sign as the event". Measured, that quantity is 0.9 or above for 2,455 of 2,494
# crash events: in a crash almost everything is down, so it has essentially no variance and
# cannot do the job the contract gave it, which was to separate idiosyncratic from systematic.
# The correlation cap keyed on it therefore fired on 99 percent of events and was acting as a
# blanket two-position limit rather than as a correlation control.
#
# The repair keeps the declared THRESHOLD of 0.7 and repairs the MEASURE: breadth_extreme is
# the fraction of eligible symbols whose same-window return is also beyond BREADTH_SIGMA in
# the same direction, in their own volatility units. An idiosyncratic dislocation scores near
# zero; a market-wide cascade scores high. The original near-constant measure is retained as
# a feature so the record shows both.
BREADTH_SIGMA = 2.0


# ----------------------------------------------------------------------------- features

def build_features(flat: dict, elig: dict, events: dict, k: int) -> np.ndarray:
    """Dimensionless conditioning features, every one causal at the decision bar."""
    close, qv = flat["close"], flat["quote_volume"]
    trades, taker = flat["trades"], flat["taker_buy_quote"]
    high, low = flat["high"], flat["low"]
    n_bars, n_sym = close.shape
    day_index = np.repeat(np.arange(flat["n_days"]), BARS_PER_DAY)
    eligible_bar = elig["eligible"][day_index]

    with np.errstate(invalid="ignore", divide="ignore"):
        k_return = np.full_like(close, np.nan)
        k_return[k:] = np.log(close[k:] / close[:-k])

    # Panel-wide z of the same k-bar window, so breadth can be measured in each symbol's own
    # volatility units instead of by sign alone. Sigma excludes the event window, as declared.
    from claude_l041_cascade_events import (  # noqa: PLC0415
        VOL_MIN_COUNT, VOL_WINDOW, _rolling_std_excluding,
    )
    with np.errstate(invalid="ignore", divide="ignore"):
        bar_ret = np.full_like(close, np.nan)
        bar_ret[1:] = np.log(close[1:] / close[:-1])
    bar_ret[~np.isfinite(bar_ret)] = np.nan
    panel_sigma = _rolling_std_excluding(bar_ret, VOL_WINDOW, lag=k, min_count=VOL_MIN_COUNT)
    with np.errstate(invalid="ignore", divide="ignore"):
        panel_z = k_return / (panel_sigma * np.sqrt(k))

    rows = []
    for i in range(events["bar"].size):
        t = int(events["bar"][i])
        j = int(events["symbol"][i])
        window = slice(t - k + 1, t + 1)
        trail = slice(t - 671, t + 1)

        qv_e = np.nansum(qv[window, j])
        tk_e = np.nansum(taker[window, j])
        tr_e = np.nansum(trades[window, j])
        ofi_event = (2.0 * tk_e - qv_e) / qv_e if qv_e > 0 else 0.0

        trail96 = slice(t - 95, t + 1)
        qv_t = np.nansum(qv[trail96, j])
        tk_t = np.nansum(taker[trail96, j])
        ofi_trail = (2.0 * tk_t - qv_t) / qv_t if qv_t > 0 else 0.0

        bar_qv = qv[trail, j]
        bar_qv = bar_qv[np.isfinite(bar_qv) & (bar_qv > 0)]
        med_qv = float(np.median(bar_qv)) if bar_qv.size > 100 else np.nan
        volume_shock = qv_e / (k * med_qv) if med_qv and med_qv > 0 else np.nan

        bar_tr = trades[trail, j]
        bar_tr = bar_tr[np.isfinite(bar_tr) & (bar_tr > 0)]
        med_tr = float(np.median(bar_tr)) if bar_tr.size > 100 else np.nan
        count_shock = tr_e / (k * med_tr) if med_tr and med_tr > 0 else np.nan

        ticket_e = qv_e / tr_e if tr_e > 0 else np.nan
        ratio = qv[trail, j] / np.where(trades[trail, j] > 0, trades[trail, j], np.nan)
        ratio = ratio[np.isfinite(ratio)]
        med_ticket = float(np.median(ratio)) if ratio.size > 100 else np.nan
        ticket_shock = ticket_e / med_ticket if med_ticket and med_ticket > 0 else np.nan

        peers = k_return[t]
        live = eligible_bar[t] & np.isfinite(peers)
        own = peers[j]
        if live.sum() > 1:
            same = np.sign(peers[live]) == np.sign(own)
            breadth = float(same.mean())
            xs_rank = float((peers[live] < own).mean())
            zs = panel_z[t]
            live_z = eligible_bar[t] & np.isfinite(zs)
            if live_z.sum() > 1:
                direction = np.sign(own)
                extreme = (zs[live_z] * direction) >= BREADTH_SIGMA
                breadth_extreme = float(extreme.mean())
            else:
                breadth_extreme = np.nan
        else:
            breadth, xs_rank, breadth_extreme = np.nan, np.nan, np.nan

        sigma = float(events["sigma"][i])
        c_now = close[t, j]
        c_96 = close[t - 96, j] if t >= 96 else np.nan
        c_672 = close[t - 672, j] if t >= 672 else np.nan
        with np.errstate(invalid="ignore", divide="ignore"):
            ret_96_z = (np.log(c_now / c_96) / (sigma * np.sqrt(96))
                        if np.isfinite(c_96) and c_96 > 0 else np.nan)
            ret_672_z = (np.log(c_now / c_672) / (sigma * np.sqrt(672))
                         if np.isfinite(c_672) and c_672 > 0 else np.nan)

        seg = close[t - k:t + 1, j]
        with np.errstate(invalid="ignore", divide="ignore"):
            bar_r = np.diff(np.log(seg))
        rv_event = np.sqrt(np.nansum(bar_r ** 2))
        rv_expansion = rv_event / (sigma * np.sqrt(k)) if sigma > 0 else np.nan

        hi = np.nanmax(high[window, j])
        lo = np.nanmin(low[window, j])
        close_loc = ((c_now - lo) / (hi - lo)) if np.isfinite(hi) and hi > lo else np.nan

        bar_of_day = t % BARS_PER_DAY
        day_of_week = int((flat["day_ms"][t // BARS_PER_DAY] // 86_400_000 + 4) % 7)
        rows.append([
            float(events["jump_z"][i]), abs(float(events["jump_z"][i])),
            ofi_event, ofi_trail, ofi_event - ofi_trail, volume_shock, count_shock,
            ticket_shock, breadth_extreme, breadth, xs_rank, ret_96_z, ret_672_z,
            rv_expansion, close_loc,
            np.sin(2 * np.pi * bar_of_day / BARS_PER_DAY),
            np.cos(2 * np.pi * bar_of_day / BARS_PER_DAY),
            np.sin(2 * np.pi * day_of_week / 7.0),
            np.cos(2 * np.pi * day_of_week / 7.0),
        ])
    return np.asarray(rows, dtype=np.float64)


# ------------------------------------------------------------------------------ outcomes

def resolve_outcomes(flat: dict, events: dict, cell: dict, entry_offset: int) -> dict:
    """Barrier-resolved gross outcome per event at a chosen entry delay."""
    d = np.abs(events["dislocation"])
    side = cell["trade_side"]
    target, stop, horizon = cell["target"], cell["stop"], cell["horizon"]
    entry_bar = events["bar"] + 1 + entry_offset
    entry = flat["open"][entry_bar, events["symbol"]]
    idx = entry_bar[:, None] + np.arange(MAX_HORIZON, dtype=np.int64)[None, :]
    idx = np.minimum(idx, flat["high"].shape[0] - 1)
    col = events["symbol"][:, None]
    paths = {"high": flat["high"][idx, col], "low": flat["low"][idx, col],
             "close": flat["close"][idx, col]}
    if side > 0:
        up, dn = entry * (1.0 + target * d), entry * (1.0 - stop * d)
    else:
        up, dn = entry * (1.0 + stop * d), entry * (1.0 - target * d)
    fp = first_passage(paths, entry, up, dn, horizon)
    label = fp["label"]
    hit_t = label == (1 if side > 0 else -1)
    hit_s = label == (-1 if side > 0 else 1)
    timeout = label == 0
    gross = np.where(hit_t, target * d, np.where(hit_s, -stop * d, 0.0))
    gross = np.where(timeout, side * fp["timeout_return"], gross)
    bars = np.where(np.isfinite(fp["bars_to_resolution"]), fp["bars_to_resolution"], horizon)
    with np.errstate(invalid="ignore"):
        max_up = np.nanmax(paths["high"][:, :horizon], axis=1) / entry - 1.0
        max_dn = np.nanmin(paths["low"][:, :horizon], axis=1) / entry - 1.0
    return {
        "gross": gross, "entry": entry, "entry_bar": entry_bar,
        "bars_held": bars, "resolution_bar": entry_bar + bars.astype(np.int64),
        "hit_target": hit_t, "hit_stop": hit_s, "timeout": timeout,
        "mfe": max_up if side > 0 else -max_dn,
        "mae": max_dn if side > 0 else -max_up,
        "target_distance": target * d, "stop_distance": stop * d,
    }


# --------------------------------------------------------------------------------- models

def ridge(x: np.ndarray, y: np.ndarray, l2: float) -> np.ndarray:
    design = np.column_stack([np.ones(x.shape[0]), x])
    penalty = l2 * np.eye(design.shape[1])
    penalty[0, 0] = 0.0
    return np.linalg.solve(design.T @ design + penalty, design.T @ y)


def logistic_l2(x: np.ndarray, y: np.ndarray, l2: float, iters: int = 60) -> np.ndarray:
    design = np.column_stack([np.ones(x.shape[0]), x])
    w = np.zeros(design.shape[1])
    penalty = l2 * np.eye(design.shape[1])
    penalty[0, 0] = 0.0
    for _ in range(iters):
        eta = np.clip(design @ w, -30, 30)
        p = 1.0 / (1.0 + np.exp(-eta))
        grad = design.T @ (y - p) - penalty @ w
        weight = np.clip(p * (1.0 - p), 1e-8, None)
        hess = design.T @ (design * weight[:, None]) + penalty
        try:
            step = np.linalg.solve(hess, grad)
        except np.linalg.LinAlgError:
            break
        w = w + step
        if np.max(np.abs(step)) < 1e-8:
            break
    return w


def apply_linear(w: np.ndarray, x: np.ndarray) -> np.ndarray:
    return np.column_stack([np.ones(x.shape[0]), x]) @ w


def walk_forward(features: np.ndarray, outcomes: dict, events: dict, flat: dict) -> dict:
    """Refit every 21 days on events fully resolved a day earlier. No label overlap ever."""
    n = features.shape[0]
    e_hat = np.full(n, np.nan)
    p_fav = np.full(n, np.nan)
    p_target = np.full(n, np.nan)
    p_stop = np.full(n, np.nan)
    gross = outcomes["gross"]
    usable = np.isfinite(gross) & np.isfinite(features).all(axis=1)
    resolution = outcomes["resolution_bar"]
    decision = events["bar"]
    favourable = (gross > 0).astype(np.float64)
    refits = 0
    step = REFIT_EVERY_DAYS * BARS_PER_DAY
    for start_bar in range(0, flat["n_days"] * BARS_PER_DAY, step):
        block = (decision >= start_bar) & (decision < start_bar + step) & usable
        if not block.any():
            continue
        train = usable & (resolution < start_bar - TRAIN_GAP_BARS)
        if train.sum() < MIN_TRAIN_EVENTS:
            continue
        x_train = features[train]
        mean, std = x_train.mean(axis=0), x_train.std(axis=0)
        std = np.where(std > 1e-12, std, 1.0)
        xs = (x_train - mean) / std
        w_e = ridge(xs, gross[train], RIDGE_L2)
        w_f = logistic_l2(xs, favourable[train], LOGIT_L2)
        w_t = logistic_l2(xs, outcomes["hit_target"][train].astype(np.float64), LOGIT_L2)
        w_s = logistic_l2(xs, outcomes["hit_stop"][train].astype(np.float64), LOGIT_L2)
        refits += 1
        xb = (features[block] - mean) / std
        e_hat[block] = apply_linear(w_e, xb)
        p_fav[block] = 1.0 / (1.0 + np.exp(-np.clip(apply_linear(w_f, xb), -30, 30)))
        p_target[block] = 1.0 / (1.0 + np.exp(-np.clip(apply_linear(w_t, xb), -30, 30)))
        p_stop[block] = 1.0 / (1.0 + np.exp(-np.clip(apply_linear(w_s, xb), -30, 30)))
    return {"e_hat": e_hat, "p_favourable": p_fav, "p_target": p_target, "p_stop": p_stop,
            "refits": refits, "usable": usable}


# ------------------------------------------------------------------------------- replay

def replay(flat: dict, elig: dict, events: dict, features: np.ndarray, outcomes: dict,
           model: dict, *, risk_fraction: float, round_trip: float, policy: str,
           collect: bool = False) -> dict:
    """Portfolio replay with concurrency, symbol, correlation, gross and participation caps."""
    n_bars_total = flat["n_days"] * BARS_PER_DAY
    daily = np.zeros(flat["n_days"])
    open_positions: list[dict] = []
    taken: list[dict] = []
    declines: dict[str, int] = {}
    opportunities: list[Opportunity] = []
    day_index = np.repeat(np.arange(flat["n_days"]), BARS_PER_DAY)
    eligible_bar = elig["eligible"][day_index]
    breadth_col = FEATURES.index("breadth_extreme")
    order = np.argsort(events["bar"], kind="stable")
    side = CELL["trade_side"]

    for i in order:
        t = int(events["bar"][i])
        entry_bar = int(outcomes["entry_bar"][i])
        open_positions = [p for p in open_positions if p["resolution_bar"] > entry_bar]
        gross = outcomes["gross"][i]
        e_hat = model["e_hat"][i]
        symbol = flat["symbols"][int(events["symbol"][i])]
        stop_distance = float(outcomes["stop_distance"][i])
        decision_ts = int(flat["bar_ms"][t])
        entry_ts = int(flat["bar_ms"][min(entry_bar, n_bars_total - 1)])
        bars_held = float(outcomes["bars_held"][i])

        trade_side = side
        if policy == "SIGN_FLIPPED":
            trade_side = -side
        realised = gross if policy != "SIGN_FLIPPED" else -gross

        reason = None
        if not np.isfinite(gross) or not np.isfinite(stop_distance) or stop_distance <= 0:
            reason = "UNRESOLVABLE"
        elif policy == "CONDITIONAL" and not np.isfinite(e_hat):
            reason = "NO_MODEL_YET"
        elif policy == "CONDITIONAL" and (e_hat - round_trip) <= 0:
            reason = "NEGATIVE_NET_EXPECTANCY"
        elif len(open_positions) >= MAX_CONCURRENT:
            reason = "CONCURRENCY_CAP"
        elif any(p["symbol"] == symbol for p in open_positions):
            reason = "SYMBOL_ALREADY_OPEN"
        else:
            breadth = features[i, breadth_col]
            same_dir = sum(1 for p in open_positions if p["side"] == trade_side)
            if (np.isfinite(breadth) and breadth > BREADTH_CORRELATION_THRESHOLD
                    and same_dir >= MAX_SAME_DIRECTION_WHEN_BROAD):
                reason = "CORRELATION_CAP"

        notional = 0.0
        if reason is None:
            notional = risk_fraction * CAPITAL / stop_distance
            notional = min(notional, MAX_SYMBOL_FRACTION * CAPITAL)
            gross_open = sum(p["notional"] for p in open_positions)
            notional = min(notional, max(MAX_GROSS_FRACTION * CAPITAL - gross_open, 0.0))
            bar_qv = flat["quote_volume"][entry_bar, int(events["symbol"][i])]
            if np.isfinite(bar_qv) and bar_qv > 0:
                notional = min(notional, PARTICIPATION_CAP * bar_qv)
            if notional < MIN_NOTIONAL:
                reason = "TOO_SMALL_AFTER_CAPS"
                notional = 0.0

        expected_days = max(bars_held * BAR_SECONDS / 86_400.0, 1e-9)
        net_expected = (e_hat if np.isfinite(e_hat) else 0.0) - round_trip
        if reason is None and policy == "CONDITIONAL":
            if net_expected / expected_days * 1e4 < MIN_NET_PER_DAY_BPS:
                reason = "BELOW_PER_DAY_FLOOR"
                notional = 0.0

        if reason is None:
            pnl = realised * notional - round_trip * notional
            resolution_bar = int(outcomes["resolution_bar"][i])
            resolution_day = min(resolution_bar // BARS_PER_DAY, flat["n_days"] - 1)
            daily[resolution_day] += pnl
            open_positions.append({"resolution_bar": resolution_bar, "symbol": symbol,
                                   "side": trade_side, "notional": notional})
            taken.append({"i": int(i), "symbol": symbol, "day": resolution_day,
                          "pnl": float(pnl), "notional": float(notional),
                          "gross": float(realised), "bars_held": bars_held})
        else:
            declines[reason] = declines.get(reason, 0) + 1

        if collect:
            opportunities.append(Opportunity(
                lineage=LINEAGE, model_version=MODEL_VERSION, mechanism=MECHANISM,
                symbol=symbol, decision_ts_ms=decision_ts, entry_ts_ms=entry_ts,
                direction=(LONG if trade_side > 0 else SHORT) if reason is None else FLAT,
                horizon_bars=CELL["horizon"], bar_seconds=BAR_SECONDS,
                dislocation=float(events["dislocation"][i]),
                expected_return_gross=float(e_hat) if np.isfinite(e_hat) else 0.0,
                round_trip_cost=round_trip,
                net_expected_return=float(net_expected),
                probability_favourable=(float(model["p_favourable"][i])
                                        if np.isfinite(model["p_favourable"][i]) else None),
                expected_mfe=None, expected_mae=None,
                expected_bars_held=bars_held,
                target_distance=float(outcomes["target_distance"][i]),
                stop_distance=stop_distance if np.isfinite(stop_distance) else 0.0,
                risk_fraction=(risk_fraction if reason is None else 0.0),
                notional=notional, leverage=notional / CAPITAL,
                taken=reason is None, decline_reason=reason,
                invalidation=(f"close beyond {CELL['stop']:g}x the dislocation against the "
                              f"position, or {CELL['horizon']} bars elapsed"),
                proposed_exit=(f"first touch of +{CELL['target']:g}x or -{CELL['stop']:g}x the "
                               f"dislocation, else close at bar {CELL['horizon']}"),
                features={name: (float(features[i, k]) if np.isfinite(features[i, k]) else 0.0)
                          for k, name in enumerate(FEATURES)},
                universe_eligible=int(eligible_bar[t].sum()),
                concurrent_positions=len(open_positions),
            ))

    return {"daily": daily, "taken": taken, "declines": declines,
            "opportunities": opportunities}


# ------------------------------------------------------------------------------- metrics

def metrics(daily: np.ndarray, capital: float = CAPITAL) -> dict:
    if daily.size == 0 or not np.isfinite(daily).any():
        return {}
    mean = float(np.mean(daily))
    std = float(np.std(daily, ddof=1))
    equity = capital + np.cumsum(daily)
    peak = np.maximum.accumulate(equity)
    dd = float(np.max((peak - equity) / peak)) if (peak > 0).all() else float("nan")
    losing = np.where(daily < 0, 1, 0)
    run, best = 0, 0
    for value in losing:
        run = run + 1 if value else 0
        best = max(best, run)
    negative = daily[daily < 0]
    tail = np.quantile(daily, 0.05)
    return {
        "days": int(daily.size),
        "total_pnl": float(np.sum(daily)),
        "annualised_return": mean * 365.25 / capital,
        "daily_sharpe": (mean / std * np.sqrt(365.25)) if std > 0 else float("nan"),
        "realised_max_drawdown": dd,
        "expected_shortfall_5pct_daily": float(np.mean(daily[daily <= tail]))
        if (daily <= tail).any() else float("nan"),
        "longest_losing_run_days": int(best),
        "worst_day": float(np.min(daily)),
        "best_day": float(np.max(daily)),
        "active_days": int((daily != 0).sum()),
        "mean_loss_day": float(np.mean(negative)) if negative.size else 0.0,
        "compounded_final_equity_multiple": float(np.prod(1.0 + daily / capital)),
    }


def panel_daily_returns(flat: dict, elig: dict) -> tuple[np.ndarray, np.ndarray]:
    """Equal-weight eligible-panel daily return and BTC daily return, both causal."""
    n_days, n_sym = flat["n_days"], len(flat["symbols"])
    closes = flat["close"].reshape(n_days, BARS_PER_DAY, n_sym)
    finite = np.isfinite(closes)
    last = np.full((n_days, n_sym), np.nan)
    any_bar = finite.any(axis=1)
    idx = (BARS_PER_DAY - 1) - np.argmax(finite[:, ::-1, :], axis=1)
    for j in range(n_sym):
        rows = np.flatnonzero(any_bar[:, j])
        last[rows, j] = closes[rows, idx[rows, j], j]
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = last[1:] / last[:-1] - 1.0
    ret = np.vstack([np.full((1, n_sym), np.nan), ret])
    masked = np.where(elig["eligible"], ret, np.nan)
    with np.errstate(invalid="ignore"):
        panel = np.nanmean(masked, axis=1)
    btc = ret[:, flat["symbols"].index("BTCUSDT")]
    return np.nan_to_num(panel), np.nan_to_num(btc)


def market_regression(daily: np.ndarray, panel: np.ndarray, btc: np.ndarray) -> dict:
    y = daily / CAPITAL
    design = np.column_stack([np.ones(y.size), panel, btc])
    beta, *_ = np.linalg.lstsq(design, y, rcond=None)
    resid = y - design @ beta
    dof = max(y.size - design.shape[1], 1)
    sigma2 = float((resid ** 2).sum() / dof)
    cov = sigma2 * np.linalg.pinv(design.T @ design)
    se = np.sqrt(np.diag(cov))
    return {
        "alpha_daily": float(beta[0]),
        "alpha_annualised": float(beta[0] * 365.25),
        "alpha_t_stat": float(beta[0] / se[0]) if se[0] > 0 else float("nan"),
        "beta_panel": float(beta[1]), "beta_panel_t": float(beta[1] / se[1]),
        "beta_btc": float(beta[2]), "beta_btc_t": float(beta[2] / se[2]),
    }


def stationary_bootstrap_p_value(daily: np.ndarray, rng, block: int = 10,
                                 draws: int = 2000) -> float:
    """P(mean of a block-resampled sign-flipped series >= observed mean).

    Sign flipping preserves the dependence structure the block bootstrap captures while
    imposing the null of zero mean, which is the null that matters against FLAT.
    """
    observed = float(np.mean(daily))
    n = daily.size
    count = 0
    for _ in range(draws):
        idx = np.empty(n, dtype=np.int64)
        i = 0
        while i < n:
            start = rng.integers(0, n)
            length = min(int(rng.geometric(1.0 / block)), n - i)
            idx[i:i + length] = (start + np.arange(length)) % n
            i += length
        flip = rng.choice([-1.0, 1.0], size=n)
        if float(np.mean(daily[idx] * flip)) >= observed:
            count += 1
    return (count + 1) / (draws + 1)


def random_bar_control(flat: dict, elig: dict, events: dict, outcomes: dict,
                       rng, draws: int = RANDOM_DRAWS) -> dict:
    """Same barrier geometry, same count, entries at random eligible bars instead of events.

    This prices the geometry rather than the event. Each random bar inherits a dislocation
    drawn from the event set, so the barriers are the same size distribution.
    """
    day_index = np.repeat(np.arange(flat["n_days"]), BARS_PER_DAY)
    eligible_bar = elig["eligible"][day_index]
    valid = eligible_bar & np.isfinite(flat["open"]) & (flat["open"] > 0)
    valid[:672] = False
    valid[-(MAX_HORIZON + 3):] = False
    pool_bar, pool_sym = np.nonzero(valid)
    n = events["bar"].size
    d_pool = np.abs(events["dislocation"])
    side = CELL["trade_side"]
    target, stop, horizon = CELL["target"], CELL["stop"], CELL["horizon"]
    means = np.empty(draws)
    for draw in range(draws):
        pick = rng.integers(0, pool_bar.size, size=n)
        fake = {"bar": pool_bar[pick], "symbol": pool_sym[pick],
                "dislocation": -d_pool[rng.permutation(n)] if side > 0
                else d_pool[rng.permutation(n)]}
        res = resolve_outcomes(flat, fake, CELL, entry_offset=0)
        g = res["gross"][np.isfinite(res["gross"])]
        means[draw] = float(np.mean(g)) if g.size else np.nan
    observed = float(np.nanmean(outcomes["gross"]))
    return {
        "draws": draws,
        "observed_event_mean_pct": observed * 100.0,
        "random_mean_pct": float(np.nanmean(means)) * 100.0,
        "random_p95_pct": float(np.nanquantile(means, 0.95)) * 100.0,
        "random_max_pct": float(np.nanmax(means)) * 100.0,
        "percentile_of_observed": float((means < observed).mean()),
        "verdict": ("event beats every random draw" if observed > np.nanmax(means)
                    else "random draws reach the event result -- geometry, not event"),
    }


def calibration(p: np.ndarray, y: np.ndarray) -> dict:
    ok = np.isfinite(p) & np.isfinite(y)
    p, y = p[ok], y[ok]
    if p.size < 200:
        return {"n": int(p.size)}
    base = float(y.mean())
    brier = float(np.mean((p - y) ** 2))
    brier_base = float(np.mean((base - y) ** 2))
    pos, neg = p[y == 1], p[y == 0]
    auc = float("nan")
    if pos.size and neg.size:
        auc = float((pos[:, None] > neg[None, :]).mean()
                    + 0.5 * (pos[:, None] == neg[None, :]).mean())
    edges = np.quantile(p, np.linspace(0, 1, 6))
    bins = []
    for i in range(5):
        upper = p <= edges[i + 1] if i == 4 else p < edges[i + 1]
        m = (p >= edges[i]) & upper
        if m.sum() >= 20:
            bins.append({"bin": i + 1, "mean_predicted": float(p[m].mean()),
                         "observed": float(y[m].mean()), "n": int(m.sum())})
    return {"n": int(p.size), "base_rate": base, "brier": brier,
            "brier_at_base_rate": brier_base, "beats_base_rate": brier < brier_base,
            "auc": auc, "reliability": bins}


def concentration(taken: list[dict], flat: dict) -> dict:
    if not taken:
        return {}
    pnl = np.array([t["pnl"] for t in taken])
    symbols = np.array([t["symbol"] for t in taken])
    days = np.array([t["day"] for t in taken])
    stamps = flat["day_ms"][days].astype("datetime64[ms]").astype("datetime64[D]")
    months = np.array([str(s)[:7] for s in stamps])
    years = np.array([str(s)[:4] for s in stamps])
    total_pos = float(pnl[pnl > 0].sum())

    def share(keys):
        out = {}
        for key in set(keys.tolist()):
            m = keys == key
            out[key] = float(pnl[m][pnl[m] > 0].sum() / total_pos) if total_pos > 0 else 0.0
        return dict(sorted(out.items(), key=lambda kv: -kv[1]))

    sym_share, month_share = share(symbols), share(months)
    return {
        "trades": len(taken),
        "max_symbol_share_of_gross_positive": max(sym_share.values()) if sym_share else 0.0,
        "max_symbol": next(iter(sym_share)) if sym_share else None,
        "max_month_share_of_gross_positive": max(month_share.values()) if month_share else 0.0,
        "max_month": next(iter(month_share)) if month_share else None,
        "top_5_symbols": dict(list(sym_share.items())[:5]),
        "top_5_months": dict(list(month_share.items())[:5]),
        "by_year": {year: {"trades": int((years == year).sum()),
                           "pnl": float(pnl[years == year].sum())}
                    for year in sorted(set(years.tolist()))},
    }


def sizing_diagnostic(events: dict, outcomes: dict, round_trip: float) -> dict:
    """Where does the expectancy live, and does the declared sizing rule aim at it?

    The contract sizes by risk parity: notional = risk * equity / stop_distance, and the stop
    distance IS the dislocation. So a small dislocation attracts a large position. If the
    expectancy is proportional to the dislocation -- which is what a cascade-overshoot
    mechanism implies and what the contract's own declared prediction said -- then risk parity
    puts the most capital exactly where the least edge is. That is measurable, so it is
    measured rather than argued.
    """
    d = np.abs(events["dislocation"])
    g = outcomes["gross"]
    ok = np.isfinite(d) & np.isfinite(g)
    d, g = d[ok], g[ok]
    edges = np.quantile(d, np.linspace(0, 1, 6))
    quintiles = []
    for i in range(5):
        upper = d <= edges[i + 1] if i == 4 else d < edges[i + 1]
        sel = (d >= edges[i]) & upper
        if sel.sum() < 20:
            continue
        rp = np.minimum(0.005 * CAPITAL / d[sel], MAX_SYMBOL_FRACTION * CAPITAL)
        quintiles.append({
            "quintile": i + 1,
            "dislocation_from_pct": float(edges[i] * 100.0),
            "dislocation_to_pct": float(edges[i + 1] * 100.0),
            "n": int(sel.sum()),
            "mean_gross_pct": float(g[sel].mean() * 100.0),
            "median_gross_pct": float(np.median(g[sel]) * 100.0),
            "share_positive": float((g[sel] > 0).mean()),
            "net_of_decision_cost_pct": float((g[sel].mean() - round_trip) * 100.0),
            "risk_parity_mean_notional": float(rp.mean()),
            "risk_parity_net_contribution": float(((g[sel] - round_trip) * rp).sum()),
        })
    rp_all = np.minimum(0.005 * CAPITAL / d, MAX_SYMBOL_FRACTION * CAPITAL)
    equal = np.full(d.size, 10_000.0)
    return {
        "by_dislocation_quintile": quintiles,
        "counterfactual_no_caps_no_concurrency": {
            "equal_notional_10k_total_net": float(((g - round_trip) * equal).sum()),
            "risk_parity_total_net": float(((g - round_trip) * rp_all).sum()),
            "equal_notional_weighted_mean_gross_pct": float(
                (g * equal).sum() / equal.sum() * 100.0),
            "risk_parity_weighted_mean_gross_pct": float(
                (g * rp_all).sum() / rp_all.sum() * 100.0),
        },
        "reading": "the two columns use the SAME trades, the SAME costs and the SAME "
                   "outcomes. Only the sizing rule differs, and it changes the sign of the "
                   "result. For a mechanism whose payoff scales with the dislocation, risk "
                   "parity is not risk management, it is inverse-alpha weighting.",
    }


def main() -> None:
    rng = np.random.default_rng(SEED)
    charges = json.loads(SPREAD.read_text(encoding="utf-8"))["round_trip_charges_bps"]
    round_trips = {name: charges[name] / 1e4
                   for name in ("BASELINE", "ADVERSE", "EVENT_CONDITIONAL")}
    decision_cost = round_trips["EVENT_CONDITIONAL"]
    print(f"round-trip charges (bp): " + "  ".join(
        f"{k} {v * 1e4:.1f}" for k, v in round_trips.items()))
    print(f"decision scenario: EVENT_CONDITIONAL at {decision_cost * 1e4:.1f}bp "
          f"({charges['EVENT_CONDITIONAL_source']})")

    flat = load_flat_panel()
    elig = daily_eligibility(flat)
    events_all = detect_events(flat, elig, CELL["k"], CELL["z"])
    mask = (events_all["dislocation"] < 0 if CELL["polarity"] == "CRASH"
            else events_all["dislocation"] > 0)
    events = {k: (v[mask] if isinstance(v, np.ndarray) else v)
              for k, v in events_all.items() if k != "n"}
    print(f"\nevents: {events['bar'].size} {CELL['polarity']} at K={CELL['k']} Z={CELL['z']:g}")

    features = build_features(flat, elig, events, CELL["k"])
    panel_ret, btc_ret = panel_daily_returns(flat, elig)
    stamps = flat["bar_ms"][events["bar"]].astype("datetime64[ms]").astype("datetime64[D]")
    early = stamps < WALK_FORWARD_SPLIT

    results: dict[str, dict] = {}
    for entry_offset, entry_name in ((0, "contract_open_t+1"), (1, "reachable_open_t+2")):
        outcomes = resolve_outcomes(flat, events, CELL, entry_offset)
        model = walk_forward(features, outcomes, events, flat)
        scored = np.isfinite(model["e_hat"])
        print(f"\n=== entry {entry_name}: {model['refits']} refits, "
              f"{int(scored.sum())} of {events['bar'].size} events scored ===")

        cal_fav = calibration(model["p_favourable"], (outcomes["gross"] > 0).astype(float))
        cal_tgt = calibration(model["p_target"], outcomes["hit_target"].astype(float))
        print(f"  calibration P(favourable): base {cal_fav.get('base_rate', float('nan')):.3f} "
              f"Brier {cal_fav.get('brier', float('nan')):.4f} vs base "
              f"{cal_fav.get('brier_at_base_rate', float('nan')):.4f}  "
              f"beats={cal_fav.get('beats_base_rate')}  AUC {cal_fav.get('auc', float('nan')):.3f}")

        ladder = []
        chosen = None
        for risk in RISK_LADDER:
            run = replay(flat, elig, events, features, outcomes, model,
                         risk_fraction=risk, round_trip=decision_cost, policy="CONDITIONAL")
            m = metrics(run["daily"])
            boot = bootstrap_p95_drawdown(run["daily"], CAPITAL, rng)
            row = {"risk_fraction": risk, **m, **boot,
                   "within_budget": bool(boot["boot_p95"] <= DRAWDOWN_BUDGET),
                   "trades": len(run["taken"])}
            ladder.append(row)
            if row["within_budget"]:
                chosen = (risk, run, row)
        if chosen is None:
            # Not a crash and not a reason to stop: the whole ladder losing money is itself
            # the result, and the controls below are what explain it. The smallest rung is
            # carried forward so the diagnosis runs on something.
            print(f"  NO risk level fits the {DRAWDOWN_BUDGET * 100:.0f}% drawdown budget -- "
                  f"reporting the smallest rung and diagnosing why")
            risk = RISK_LADDER[0]
            run = replay(flat, elig, events, features, outcomes, model,
                         risk_fraction=risk, round_trip=decision_cost, policy="CONDITIONAL")
            row = {"risk_fraction": risk, **metrics(run["daily"]),
                   **bootstrap_p95_drawdown(run["daily"], CAPITAL, rng),
                   "within_budget": False, "trades": len(run["taken"])}
        else:
            print(f"  reported point: risk/campaign {risk * 100:.2f}%  trades {row['trades']}  "
              f"ann {row['annualised_return'] * 100:+.2f}%  Sharpe {row['daily_sharpe']:.3f}  "
              f"p95DD {row['boot_p95'] * 100:.2f}%  ES5% ${row['expected_shortfall_5pct_daily']:,.0f}")

        controls: dict[str, dict] = {}
        for policy in ("UNCONDITIONAL_EVENT", "SIGN_FLIPPED"):
            ctl = replay(flat, elig, events, features, outcomes, model,
                         risk_fraction=risk, round_trip=decision_cost, policy=policy)
            controls[policy] = {**metrics(ctl["daily"]), "trades": len(ctl["taken"]),
                                "declines": ctl["declines"]}
        controls["FLAT"] = {"annualised_return": 0.0, "daily_sharpe": 0.0, "total_pnl": 0.0}
        panel_scaled_sharpe = (float(np.mean(panel_ret) / np.std(panel_ret, ddof=1)
                                     * np.sqrt(365.25)) if np.std(panel_ret) > 0 else float("nan"))
        controls["BUY_AND_HOLD_PANEL"] = {
            "daily_sharpe": panel_scaled_sharpe,
            "annualised_return_unscaled": float(np.mean(panel_ret) * 365.25),
            "note": "equal-weight eligible panel, Sharpe is scale-free so risk-matching does "
                    "not change it",
        }
        print(f"  controls: unconditional ann "
              f"{controls['UNCONDITIONAL_EVENT']['annualised_return'] * 100:+.2f}% "
              f"(Sharpe {controls['UNCONDITIONAL_EVENT']['daily_sharpe']:.3f}, "
              f"{controls['UNCONDITIONAL_EVENT']['trades']} trades)   "
              f"sign-flipped ann {controls['SIGN_FLIPPED']['annualised_return'] * 100:+.2f}%   "
              f"panel Sharpe {panel_scaled_sharpe:.3f}")

        reg = market_regression(run["daily"], panel_ret, btc_ret)
        print(f"  market regression: alpha {reg['alpha_annualised'] * 100:+.2f}%/yr "
              f"(t {reg['alpha_t_stat']:+.2f})  beta_panel {reg['beta_panel']:+.4f} "
              f"beta_btc {reg['beta_btc']:+.4f}")

        p_value = stationary_bootstrap_p_value(run["daily"], rng)
        halves = {"first_2020_2022": metrics(run["daily"][:np.searchsorted(
                      flat["day_ms"].astype("datetime64[ms]").astype("datetime64[D]"),
                      WALK_FORWARD_SPLIT)]),
                  "second_2023_2024": metrics(run["daily"][np.searchsorted(
                      flat["day_ms"].astype("datetime64[ms]").astype("datetime64[D]"),
                      WALK_FORWARD_SPLIT):])}
        origins = {}
        dates = flat["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
        for year in (2020, 2021, 2022, 2023, 2024):
            m = (dates >= np.datetime64(f"{year}-01-01")) & (dates < np.datetime64(f"{year + 1}-01-01"))
            if m.sum() > 100:
                origins[str(year)] = metrics(run["daily"][m])
        conc = concentration(run["taken"], flat)
        cost_ladder = {}
        for bps in (0, 8, 16, 22, 32, 42, 60, 80, 100, 140):
            cl = replay(flat, elig, events, features, outcomes, model,
                        risk_fraction=risk, round_trip=bps / 1e4, policy="UNCONDITIONAL_EVENT")
            cost_ladder[f"{bps}bp"] = {"annualised_return": metrics(cl["daily"]).get(
                "annualised_return"), "total_pnl": metrics(cl["daily"]).get("total_pnl")}
        print(f"  halves: {halves['first_2020_2022']['annualised_return'] * 100:+.2f}% / "
              f"{halves['second_2023_2024']['annualised_return'] * 100:+.2f}%   "
              f"years " + " ".join(
                  f"{y}:{v['annualised_return'] * 100:+.1f}%" for y, v in origins.items()))
        print(f"  bootstrap p-value against FLAT: {p_value:.4f}")
        print(f"  concentration: max symbol {conc.get('max_symbol_share_of_gross_positive', 0) * 100:.1f}% "
              f"({conc.get('max_symbol')})  max month "
              f"{conc.get('max_month_share_of_gross_positive', 0) * 100:.1f}% ({conc.get('max_month')})")
        print(f"  cost ladder (unconditional, annualised): " + "  ".join(
            f"{k}:{(v['annualised_return'] or 0) * 100:+.1f}%" for k, v in cost_ladder.items()))

        results[entry_name] = {
            "entry_offset_bars": entry_offset,
            "refits": model["refits"], "events_scored": int(scored.sum()),
            "calibration_favourable": cal_fav, "calibration_target_first": cal_tgt,
            "ladder": ladder,
            "operating_point": {"risk_fraction": risk, **row},
            "any_rung_within_drawdown_budget": chosen is not None,
            "sizing_diagnostic": sizing_diagnostic(events, outcomes, decision_cost),
            "controls": controls, "market_regression": reg,
            "bootstrap_p_value_vs_flat": p_value,
            "walk_forward_halves": halves, "rolling_origins": origins,
            "concentration": conc, "cost_ladder_bps": cost_ladder,
            "declines": run["declines"],
        }

    # Random-bar control and the opportunity artifact, both on the contract entry.
    outcomes = resolve_outcomes(flat, events, CELL, 0)
    model = walk_forward(features, outcomes, events, flat)
    random_ctl = random_bar_control(flat, elig, events, outcomes, rng)
    print(f"\n=== random-bar control ({random_ctl['draws']} draws) ===")
    print(f"  observed event mean {random_ctl['observed_event_mean_pct']:+.3f}%   "
          f"random mean {random_ctl['random_mean_pct']:+.3f}%   "
          f"random p95 {random_ctl['random_p95_pct']:+.3f}%   "
          f"random max {random_ctl['random_max_pct']:+.3f}%")
    print(f"  {random_ctl['verdict']}")

    print("\n=== where the expectancy lives, and where the declared sizing rule aims ===")
    diag = sizing_diagnostic(events, outcomes, decision_cost)
    for q in diag["by_dislocation_quintile"]:
        print(f"  q{q['quintile']}  d {q['dislocation_from_pct']:6.2f}%..{q['dislocation_to_pct']:6.2f}%  "
              f"n={q['n']:4d}  mean gross {q['mean_gross_pct']:+7.3f}%  "
              f"net {q['net_of_decision_cost_pct']:+7.3f}%  "
              f"risk-parity notional ${q['risk_parity_mean_notional']:>7,.0f}  "
              f"contribution ${q['risk_parity_net_contribution']:>+9,.0f}")
    cf = diag["counterfactual_no_caps_no_concurrency"]
    print(f"  same trades, same costs: equal $10k notional "
          f"${cf['equal_notional_10k_total_net']:+,.0f}   "
          f"risk parity ${cf['risk_parity_total_net']:+,.0f}")

    best_risk = results["contract_open_t+1"]["operating_point"]["risk_fraction"]
    final = replay(flat, elig, events, features, outcomes, model, risk_fraction=best_risk,
                   round_trip=decision_cost, policy="CONDITIONAL", collect=True)
    digest = write_jsonl(OPPORTUNITIES, final["opportunities"])
    taken_count = sum(1 for o in final["opportunities"] if o.taken)
    print(f"\nwrote {len(final['opportunities'])} opportunity objects "
          f"({taken_count} taken, {len(final['opportunities']) - taken_count} FLAT) "
          f"sha256 {digest[:16]}...")

    payload = {
        "lineage": LINEAGE,
        "stage": "2_vertical_route_signal_to_attribution",
        "contract": "artifacts/freezes/m09_lineage_041_cascade_reversion_development_contract.json",
        "selected_cell": CELL,
        "selection_provenance": "chosen by the contract's rule on the FIRST walk-forward half "
                                "only; see m09_lineage_041_selection_and_entry_stress.json",
        "model": {"version": MODEL_VERSION, "features": FEATURES,
                  "ridge_l2": RIDGE_L2, "logistic_l2": LOGIT_L2,
                  "refit_every_days": REFIT_EVERY_DAYS,
                  "min_train_events": MIN_TRAIN_EVENTS,
                  "train_gap_bars": TRAIN_GAP_BARS,
                  "declared_deviation": "the contract's expectancy decomposition is kept but "
                      "E[timeout return] is estimated CONDITIONALLY by ridge rather than as a "
                      "training constant, because the barriers bind in about 3 percent of "
                      "events at this cell and a constant timeout term makes the expectancy "
                      "nearly invariant across events and unable to discriminate. The two "
                      "barrier probabilities are still fitted and reported."},
        "round_trip_charges_bps": {k: v * 1e4 for k, v in round_trips.items()},
        "decision_cost_source": charges["EVENT_CONDITIONAL_source"],
        "risk_caps": {"max_concurrent": MAX_CONCURRENT,
                      "max_symbol_fraction": MAX_SYMBOL_FRACTION,
                      "max_gross_fraction": MAX_GROSS_FRACTION,
                      "participation_cap": PARTICIPATION_CAP,
                      "breadth_correlation_threshold": BREADTH_CORRELATION_THRESHOLD,
                      "max_same_direction_when_broad": MAX_SAME_DIRECTION_WHEN_BROAD},
        "universe_health": {
            "eligible_symbols_per_day_mean": float(elig["eligible_per_day"].mean()),
            "days_below_10_eligible": int((elig["eligible_per_day"] < 10).sum()),
        },
        "entries": results,
        "random_bar_control": random_ctl,
        "opportunity_artifact": {
            "path": str(OPPORTUNITIES.relative_to(REPO)).replace("\\", "/"),
            "sha256": digest, "objects": len(final["opportunities"]),
            "taken": taken_count,
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float),
                   encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
