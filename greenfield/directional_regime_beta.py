"""G020 causal hidden-state routing of an unlevered high-beta directional book."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from greenfield.first_passage_distributional import block_ruin_probability, load_panel


@dataclass(frozen=True)
class Config:
    min_train: int = 730
    test_days: int = 91
    max_train: int = 1095
    purge: int = 31
    beta_window: int = 60
    liquidity_window: int = 20
    basket_names: int = 10
    basket_rebalance: int = 7
    gross: float = 0.90
    cost_one_way: float = 42e-4
    funding_per_gross_day: float = 2e-4
    score_hurdle: float = float(np.log(10.0) / 365.0)
    probability_hurdle: float = 0.50
    max_campaign: int = 60
    seed: int = 20260807


OBSERVATION_NAMES = (
    "btc_return_1d", "btc_return_7d", "btc_return_30d", "market_median_return_1d",
    "market_median_return_7d", "breadth", "dispersion", "btc_volatility_20d",
    "market_volatility_20d", "liquidity_breadth",
)


def _rolling(x: np.ndarray, window: int, statistic: str) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=float)
    for day in range(window - 1, len(x)):
        values = x[day - window + 1:day + 1]
        enough = np.isfinite(values).sum(axis=0) == window
        if statistic == "median":
            out[day, enough] = np.median(values[:, enough], axis=0)
        elif statistic == "std":
            out[day, enough] = np.std(values[:, enough], axis=0)
        else:
            raise ValueError(statistic)
    return out


def build_state(panel: dict[str, np.ndarray], config: Config = Config()) -> dict[str, np.ndarray]:
    open_, close = np.asarray(panel["open"], float), np.asarray(panel["close"], float)
    qv = np.asarray(panel["quote_volume"], float)
    symbols = np.asarray(panel["symbols"])
    btc_candidates = np.flatnonzero(symbols == "BTCUSDT")
    if len(btc_candidates) != 1:
        raise ValueError("BTCUSDT must appear exactly once")
    btc = int(btc_candidates[0])
    finite = np.isfinite(open_) & np.isfinite(close)
    age = np.cumsum(finite, axis=0)
    liquidity = _rolling(qv, config.liquidity_window, "median")
    eligible = finite & (age >= 90) & (liquidity >= 5e6)
    logc = np.where(close > 0, np.log(close), np.nan)
    close_ret = np.full_like(logc, np.nan)
    close_ret[1:] = logc[1:] - logc[:-1]
    open_ret = np.full_like(open_, np.nan)
    open_ret[1:] = open_[1:] / open_[:-1] - 1
    asset_return = np.full_like(open_, np.nan)
    entry_available = np.zeros_like(finite)
    entry_available[:-1] = np.isfinite(open_[1:])
    for day in range(len(open_) - 2):
        entry, exit_ = open_[day + 1], open_[day + 2]
        valid = np.isfinite(entry) & (entry > 0) & np.isfinite(exit_)
        asset_return[day, valid] = exit_[valid] / entry[valid] - 1

    beta = np.full_like(close, np.nan)
    for day in range(config.beta_window, len(close)):
        btc_history = open_ret[day - config.beta_window + 1:day + 1, btc]
        if not np.isfinite(btc_history).all() or np.var(btc_history) <= 0:
            continue
        for symbol in np.flatnonzero(eligible[day]):
            history = open_ret[day - config.beta_window + 1:day + 1, symbol]
            if np.isfinite(history).all():
                beta[day, symbol] = np.cov(history, btc_history, ddof=0)[0, 1] / np.var(btc_history)

    basket = np.zeros_like(close)
    current = np.zeros(close.shape[1])
    for day in range(len(close) - 2):
        if day >= config.beta_window and day % config.basket_rebalance == 0:
            names = np.flatnonzero(eligible[day] & np.isfinite(beta[day]) & (beta[day] > 0))
            order = np.argsort(beta[day, names], kind="stable")
            chosen = names[order[-config.basket_names:]]
            current = np.zeros(close.shape[1])
            if len(chosen):
                current[chosen] = 1 / len(chosen)
        basket[day] = current

    def diff(lag: int) -> np.ndarray:
        out = np.full_like(logc, np.nan)
        out[lag:] = logc[lag:] - logc[:-lag]
        return out

    median_return = np.nanmedian(np.where(eligible, close_ret, np.nan), axis=1)
    median7 = np.full(len(close), np.nan)
    btc_vol, market_vol = np.full(len(close), np.nan), np.full(len(close), np.nan)
    for day in range(20, len(close)):
        median7[day] = np.nansum(median_return[day - 6:day + 1])
        btc_vol[day] = np.nanstd(close_ret[day - 19:day + 1, btc])
        market_vol[day] = np.nanstd(median_return[day - 19:day + 1])
    observations = np.column_stack((
        close_ret[:, btc], diff(7)[:, btc], diff(30)[:, btc], median_return, median7,
        np.nanmean(np.where(eligible, close_ret > 0, np.nan), axis=1) - 0.5,
        np.nanstd(np.where(eligible, close_ret, np.nan), axis=1), btc_vol, market_vol,
        np.sum(eligible, axis=1) / close.shape[1],
    ))
    return {"observations": observations, "basket": basket, "asset_return": asset_return,
            "entry_available": entry_available, "day_ms": np.asarray(panel["day_ms"], np.int64),
            "symbols": symbols, "btc_mom60": diff(60)[:, btc]}


def _emission(x: np.ndarray, means: np.ndarray, variances: np.ndarray) -> np.ndarray:
    logp = -0.5 * np.sum(np.log(2 * np.pi * variances)[None, :, :] +
                         (x[:, None, :] - means[None, :, :]) ** 2 / variances[None, :, :], axis=2)
    logp -= np.max(logp, axis=1, keepdims=True)
    return np.exp(logp)


def hmm_fit(x: np.ndarray, states: int, iterations: int = 50) -> dict[str, np.ndarray]:
    x = np.asarray(x, float)
    mean, std = np.mean(x, axis=0), np.std(x, axis=0)
    std = np.where(std > 1e-12, std, 1.0)
    z = (x - mean) / std
    cuts = np.quantile(z[:, 2], np.linspace(0, 1, states + 1)[1:-1])
    labels = np.digitize(z[:, 2], cuts)
    means = np.vstack([np.mean(z[labels == state], axis=0) for state in range(states)])
    variances = np.vstack([np.var(z[labels == state], axis=0) + 1e-3 for state in range(states)])
    transition = np.full((states, states), 1 / states)
    initial = np.full(states, 1 / states)

    for _ in range(iterations):
        emission = _emission(z, means, variances)
        alpha = np.empty((len(z), states))
        scale = np.empty(len(z))
        alpha[0] = initial * emission[0]
        scale[0] = max(alpha[0].sum(), 1e-300)
        alpha[0] /= scale[0]
        for t in range(1, len(z)):
            alpha[t] = (alpha[t - 1] @ transition) * emission[t]
            scale[t] = max(alpha[t].sum(), 1e-300)
            alpha[t] /= scale[t]
        beta = np.ones((len(z), states))
        for t in range(len(z) - 2, -1, -1):
            beta[t] = transition @ (emission[t + 1] * beta[t + 1])
            beta[t] /= max(scale[t + 1], 1e-300)
        gamma = alpha * beta
        gamma /= np.maximum(gamma.sum(axis=1, keepdims=True), 1e-300)
        xi_sum = np.zeros((states, states))
        for t in range(len(z) - 1):
            xi = alpha[t, :, None] * transition * (emission[t + 1] * beta[t + 1])[None, :]
            xi_sum += xi / max(xi.sum(), 1e-300)
        initial = gamma[0]
        transition = xi_sum / np.maximum(xi_sum.sum(axis=1, keepdims=True), 1e-300)
        weights = gamma.sum(axis=0)
        means = (gamma.T @ z) / weights[:, None]
        for state in range(states):
            variances[state] = np.sum(gamma[:, state, None] * (z - means[state]) ** 2, axis=0) / weights[state]
        variances = np.maximum(variances, 1e-3)
    return {"mean": mean, "std": std, "means": means, "variances": variances,
            "transition": transition, "initial": initial}


def hmm_filter(model: dict[str, np.ndarray], x: np.ndarray,
               initial: np.ndarray | None = None) -> np.ndarray:
    z = (np.asarray(x, float) - model["mean"]) / model["std"]
    emission = _emission(z, model["means"], model["variances"])
    out = np.empty((len(z), len(model["initial"])))
    prior = model["initial"] if initial is None else np.asarray(initial, float)
    for t in range(len(z)):
        if t:
            prior = out[t - 1] @ model["transition"]
        value = prior * emission[t]
        out[t] = value / max(value.sum(), 1e-300)
    return out


def _period_return(current: np.ndarray, asset_return: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
    held = current != 0
    valid, missing = held & np.isfinite(asset_return), held & ~np.isfinite(asset_return)
    contribution = np.zeros_like(current)
    contribution[valid] = current[valid] * asset_return[valid]
    contribution[missing] = -np.abs(current[missing])
    pnl = float(contribution.sum())
    updated = current.copy()
    updated[valid] *= 1 + asset_return[valid]
    updated[missing] = 0
    updated /= max(1 + pnl, 1e-12)
    return pnl, updated, contribution


def replay(schedule: np.ndarray, state: dict[str, np.ndarray], config: Config) -> dict[str, object]:
    days, names = state["basket"].shape
    daily_return, daily_gross, daily_turnover = np.zeros(days), np.zeros(days), np.zeros(days)
    current = np.zeros(names)
    symbol_abs = np.zeros(names)
    campaigns, last_action, run = 0, 0, 0
    for day in range(days - 2):
        action = int(schedule[day]) if np.isfinite(schedule[day]) else 0
        if action == last_action and action:
            run += 1
        elif action:
            campaigns += 1
            run = 1
        else:
            run = 0
        if run > config.max_campaign:
            action, run = 0, 0
        target = config.gross * action * state["basket"][day]
        target = np.where(state["entry_available"][day], target, 0.0)
        turn = float(np.sum(np.abs(target - current)))
        daily_turnover[day] = turn
        current = target
        pnl, updated, contribution = _period_return(current, state["asset_return"][day])
        gross = float(np.sum(np.abs(current)))
        daily_return[day] = pnl - config.cost_one_way * turn - config.funding_per_gross_day * gross
        symbol_abs += np.abs(contribution)
        marked_gross = float(np.sum(np.abs(updated)))
        if marked_gross > 1:
            daily_return[day] -= config.cost_one_way * (marked_gross - 1)
            updated /= marked_gross
        current = updated
        daily_gross[day] = min(marked_gross, 1.0)
        last_action = action
    return {"daily_return": daily_return, "daily_gross": daily_gross,
            "daily_turnover": daily_turnover, "symbol_abs": symbol_abs, "campaigns": campaigns}


def _action_returns(state: dict[str, np.ndarray], config: Config) -> np.ndarray:
    long = replay(np.ones(len(state["day_ms"])), state, config)["daily_return"]
    short = replay(-np.ones(len(state["day_ms"])), state, config)["daily_return"]
    return np.column_stack((long, short))


def _mapping(filtered: np.ndarray, action_return: np.ndarray, train_days: np.ndarray,
             states: int, config: Config) -> tuple[np.ndarray, list[dict]]:
    mapping = np.zeros(states, np.int8)
    detail = []
    log_return = np.log(np.maximum(1 + action_return[train_days], 1e-12))
    for state_index in range(states):
        weights = filtered[:, state_index]
        utilities = np.sum(weights[:, None] * log_return, axis=0) / max(weights.sum(), 1e-12)
        probabilities = []
        for action_index in range(2):
            successes, campaigns = 0, 0
            for local in range(0, len(train_days) - 29, 30):
                if int(np.argmax(filtered[local])) != state_index:
                    continue
                values = action_return[train_days[local:local + 30], action_index]
                successes += np.prod(np.maximum(1 + values, 1e-12)) >= 1.10
                campaigns += 1
            probabilities.append((successes + 1) / (campaigns + 2))
        best = int(np.argmax(utilities))
        action = 1 if best == 0 else -1
        if utilities[best] >= config.score_hurdle and probabilities[best] >= config.probability_hurdle:
            mapping[state_index] = action
        detail.append({"state": state_index, "long_utility": float(utilities[0]),
                       "short_utility": float(utilities[1]), "long_target_probability": probabilities[0],
                       "short_target_probability": probabilities[1], "action": int(mapping[state_index])})
    return mapping, detail


def walk_forward_schedule(state: dict[str, np.ndarray], config: Config, states: int) -> tuple[np.ndarray, list[dict]]:
    observations = state["observations"]
    action_return = _action_returns(state, config)
    schedule = np.full(len(observations), np.nan)
    windows = []
    for start in range(config.min_train + config.purge, len(observations) - 2, config.test_days):
        stop = min(start + config.test_days, len(observations) - 2)
        train_stop = start - config.purge
        train_start = max(60, train_stop - config.max_train)
        train_days = np.arange(train_start, train_stop)
        train_days = train_days[np.isfinite(observations[train_days]).all(axis=1)]
        test_days = np.arange(start, stop)
        test_days = test_days[np.isfinite(observations[test_days]).all(axis=1)]
        if len(train_days) < config.min_train - 60 or not len(test_days):
            continue
        model = hmm_fit(observations[train_days], states)
        filtered_train = hmm_filter(model, observations[train_days])
        mapping, detail = _mapping(filtered_train, action_return, train_days, states, config)
        prior = filtered_train[-1] @ model["transition"]
        bridge_days = np.arange(train_stop, start)
        bridge_days = bridge_days[np.isfinite(observations[bridge_days]).all(axis=1)]
        if len(bridge_days):
            filtered_bridge = hmm_filter(model, observations[bridge_days], prior)
            prior = filtered_bridge[-1] @ model["transition"]
        filtered_test = hmm_filter(model, observations[test_days], prior)
        schedule[test_days] = mapping[np.argmax(filtered_test, axis=1)]
        windows.append({"start_day_ms": int(state["day_ms"][test_days[0]]),
                        "end_day_ms": int(state["day_ms"][test_days[-1]]),
                        "train_days": int(len(train_days)), "state_mapping": detail,
                        "action_counts": {"LONG": int(np.sum(schedule[test_days] == 1)),
                                          "SHORT": int(np.sum(schedule[test_days] == -1)),
                                          "FLAT": int(np.sum(schedule[test_days] == 0))}})
    return schedule, windows


def metrics(result: dict[str, object], state: dict[str, np.ndarray], schedule: np.ndarray,
            windows: list[dict], config: Config) -> dict[str, object]:
    scored = np.flatnonzero(np.isfinite(schedule))
    start, stop = int(scored[0]), int(scored[-1]) + 1
    values = np.asarray(result["daily_return"])[start:stop]
    safe, equity = np.maximum(1 + values, 1e-12), np.cumprod(np.maximum(1 + values, 1e-12))
    peak = np.maximum.accumulate(equity)
    tail_n, half = max(1, int(np.ceil(0.05 * len(values)))), len(values) // 2
    rolling = equity[365:] / equity[:-365] if len(equity) > 365 else np.array([])
    symbol_abs = np.asarray(result["symbol_abs"])
    window_results = []
    for window in windows:
        lo = int(np.searchsorted(state["day_ms"], window["start_day_ms"]))
        hi = int(np.searchsorted(state["day_ms"], window["end_day_ms"], side="right"))
        multiple = float(np.prod(np.maximum(1 + np.asarray(result["daily_return"])[lo:hi], 1e-12)))
        window_results.append({**window, "equity_multiple": multiple, "positive": multiple > 1})
    years = max(len(values) / 365, 1e-12)
    annual_multiple = float(np.exp(np.mean(np.log(safe)) * 365))
    return {"scored_days": len(values), "final_equity_multiple": float(equity[-1]),
            "geometric_annual_equity_multiple": annual_multiple,
            "geometric_annual_pct": float((annual_multiple - 1) * 100),
            "arithmetic_annual_pct": float(np.mean(values) * 365 * 100),
            "sharpe": float(np.mean(values) / np.std(values) * np.sqrt(365)) if np.std(values) else 0.0,
            "max_drawdown_pct": float(np.max(1 - equity / peak) * 100),
            "es95_daily_pct": float(np.mean(np.sort(values)[:tail_n]) * 100),
            "worst_day_pct": float(np.min(values) * 100),
            "first_half_multiple": float(np.prod(safe[:half])), "second_half_multiple": float(np.prod(safe[half:])),
            "median_rolling_365_multiple": float(np.median(rolling)) if len(rolling) else None,
            "minimum_rolling_365_multiple": float(np.min(rolling)) if len(rolling) else None,
            "positive_window_fraction": float(np.mean([item["positive"] for item in window_results])),
            "regime_campaigns_per_year": float(result["campaigns"] / years),
            "mean_daily_gross": float(np.mean(np.asarray(result["daily_gross"])[start:stop])),
            "turnover_per_day": float(np.mean(np.asarray(result["daily_turnover"])[start:stop])),
            "top_symbol_absolute_pnl_share": float(np.max(symbol_abs) / symbol_abs.sum()) if symbol_abs.sum() else 1.0,
            "top_five_symbol_absolute_pnl_share": float(np.sort(symbol_abs)[-5:].sum() / symbol_abs.sum()) if symbol_abs.sum() else 1.0,
            "ruin_50pct_probability": block_ruin_probability(values, config.seed),
            "walk_forward_windows": window_results, "daily_return": values}


def gates(candidate: dict[str, object], controls: dict[str, dict], stress: dict[str, object]) -> dict[str, object]:
    growth_wins = sum(candidate["geometric_annual_equity_multiple"] > item["geometric_annual_equity_multiple"]
                      for item in controls.values())
    risk_wins = sum((candidate["sharpe"] > item["sharpe"] and
                     candidate["max_drawdown_pct"] <= item["max_drawdown_pct"] and
                     candidate["es95_daily_pct"] >= item["es95_daily_pct"])
                    for item in controls.values())
    serious = {"growth_at_least_50pct": candidate["geometric_annual_equity_multiple"] >= 1.5,
               "sharpe_at_least_1_25": candidate["sharpe"] >= 1.25,
               "drawdown_at_most_25pct": candidate["max_drawdown_pct"] <= 25,
               "both_halves_positive": candidate["first_half_multiple"] > 1 and candidate["second_half_multiple"] > 1,
               "positive_windows_at_least_75pct": candidate["positive_window_fraction"] >= 0.75,
               "campaigns_per_year_at_least_12": candidate["regime_campaigns_per_year"] >= 12,
               "top_symbol_at_most_20pct": candidate["top_symbol_absolute_pnl_share"] <= 0.20,
               "top_five_at_most_60pct": candidate["top_five_symbol_absolute_pnl_share"] <= 0.60,
               "ruin_probability_zero": candidate["ruin_50pct_probability"] == 0,
               "stress_positive": stress["geometric_annual_equity_multiple"] > 1,
               "beats_every_control_growth": growth_wins == len(controls),
               "beats_three_controls_on_full_risk_set": risk_wins >= 3}
    frontier = {"annual_multiple_at_least_10": candidate["geometric_annual_equity_multiple"] >= 10,
                "median_rolling_365_at_least_10": (candidate["median_rolling_365_multiple"] or 0) >= 10,
                "minimum_rolling_365_at_least_1": (candidate["minimum_rolling_365_multiple"] or 0) >= 1,
                "serious_pass": all(serious.values())}
    return {"serious": serious, "serious_pass": all(serious.values()),
            "frontier": frontier, "frontier_pass": all(frontier.values())}


def run_campaign(panel: dict[str, np.ndarray], config: Config = Config()) -> dict[str, object]:
    state = build_state(panel, config)
    schedule3, windows3 = walk_forward_schedule(state, config, 3)
    schedule2, windows2 = walk_forward_schedule(state, config, 2)
    evaluated = np.isfinite(schedule3)
    sign_schedule = np.where(evaluated, np.where(state["btc_mom60"] > 0, 1.0, -1.0), np.nan)
    long_schedule = np.where(evaluated, 1.0, np.nan)
    short_schedule = np.where(evaluated, -1.0, np.nan)
    schedule2 = np.where(evaluated, schedule2, np.nan)
    result3 = replay(schedule3, state, config)
    controls_raw = {"ALWAYS_LONG": replay(long_schedule, state, config),
                    "ALWAYS_SHORT": replay(short_schedule, state, config),
                    "BTC60_SIGN": replay(sign_schedule, state, config),
                    "HMM_TWO_STATE": replay(schedule2, state, config)}
    candidate = metrics(result3, state, schedule3, windows3, config)
    controls = {}
    for name, result in controls_raw.items():
        schedule = schedule2 if name == "HMM_TWO_STATE" else (
            long_schedule if name == "ALWAYS_LONG" else short_schedule if name == "ALWAYS_SHORT" else sign_schedule)
        windows = windows2 if name == "HMM_TWO_STATE" else windows3
        controls[name] = metrics(result, state, schedule, windows, config)
    stress_config = Config(**{**vars(config), "cost_one_way": 70e-4, "funding_per_gross_day": 3e-4})
    stress = metrics(replay(schedule3, state, stress_config), state, schedule3, windows3, stress_config)
    return {"candidate": candidate, "controls": controls, "cost_stress": stress,
            "gates": gates(candidate, controls, stress), "model_windows": windows3,
            "two_state_windows": windows2, "observation_names": OBSERVATION_NAMES,
            "schedule": schedule3}


__all__ = ["Config", "build_state", "hmm_fit", "hmm_filter", "walk_forward_schedule", "run_campaign", "load_panel"]
