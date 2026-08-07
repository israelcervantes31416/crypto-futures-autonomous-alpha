"""G016 uncapped trend-survival learner and unlevered portfolio replay."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.isotonic import IsotonicRegression

from greenfield.first_passage_distributional import (
    FEATURE_NAMES, _ece, _normalize_probabilities, add_price_distances,
    causal_state, economic_metrics, feature_rows, load_panel,
)


SIDE_NAMES = np.array(["LONG", "SHORT"])


@dataclass(frozen=True)
class Config:
    min_train: int = 730
    test_days: int = 91
    max_train: int = 1095
    purge: int = 31
    calibration_days: int = 182
    horizons: tuple[int, ...] = (14, 30)
    min_age: int = 90
    min_liquidity: float = 5e6
    max_rows: int = 180_000
    round_trip_cost: float = 42e-4
    funding_per_day: float = 1e-4
    min_hold: int = 7
    max_hold: int = 60
    catastrophic_stop: float = 0.25
    slice_fraction: float = 0.10
    entry_gross_cap: float = 0.90
    max_positions: int = 10
    score_hurdle: float = float(np.log(10.0) / 365.0)
    probability_hurdle: float = 0.50
    seed: int = 20260807


def forward_targets(panel: dict[str, np.ndarray], state: dict[str, np.ndarray],
                    config: Config = Config()) -> dict[str, np.ndarray]:
    open_ = np.asarray(panel["open"], float)
    close = np.asarray(panel["close"], float)
    days, names = open_.shape
    shape = (days, names, 2, len(config.horizons))
    net_return = np.full(shape, np.nan, np.float32)
    log_payoff = np.full(shape, np.nan, np.float32)
    target = np.zeros(shape, np.int8)
    for horizon_index, horizon in enumerate(config.horizons):
        for decision in range(days - horizon - 1):
            symbols = np.flatnonzero(state["eligible"][decision] & np.isfinite(open_[decision + 1]))
            for symbol in symbols:
                entry = float(open_[decision + 1, symbol])
                path = close[decision + 1:decision + horizon + 1, symbol]
                exit_price = open_[decision + horizon + 1, symbol]
                if entry <= 0:
                    continue
                if not np.isfinite(path).all() or not np.isfinite(exit_price):
                    values = (-1.0, -1.0)
                else:
                    raw = float(exit_price / entry - 1)
                    values = (raw, -raw)
                for side_index, gross in enumerate(values):
                    net = max(-1.0, gross - config.round_trip_cost - config.funding_per_day * horizon)
                    net_return[decision, symbol, side_index, horizon_index] = net
                    log_payoff[decision, symbol, side_index, horizon_index] = np.log(max(1 + net, 1e-12))
                    target[decision, symbol, side_index, horizon_index] = net >= 0.10
    return {"net_return": net_return, "log_payoff": log_payoff, "target": target}


def _row_index(state: dict[str, np.ndarray], targets: dict[str, np.ndarray],
               start: int, stop: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mask = state["eligible"][start:stop] & np.isfinite(targets["net_return"][start:stop]).all(axis=(2, 3))
    day, symbol = np.where(mask)
    day += start
    return np.repeat(day, 2), np.repeat(symbol, 2), np.tile(np.array([1, -1], np.int8), len(day))


def _values(targets: dict[str, np.ndarray], index: tuple[np.ndarray, np.ndarray, np.ndarray],
            horizon_index: int) -> tuple[np.ndarray, np.ndarray]:
    days, symbols, sides = index
    side_index = (sides < 0).astype(int)
    return (targets["log_payoff"][days, symbols, side_index, horizon_index],
            targets["target"][days, symbols, side_index, horizon_index])


def _classifier(config: Config) -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        learning_rate=0.05, max_iter=80, max_leaf_nodes=15, min_samples_leaf=50,
        l2_regularization=1.0, max_bins=127, early_stopping=False, random_state=config.seed,
    )


def _regressor(config: Config) -> HistGradientBoostingRegressor:
    return HistGradientBoostingRegressor(
        learning_rate=0.05, max_iter=100, max_leaf_nodes=15, min_samples_leaf=50,
        l2_regularization=1.0, max_bins=127, early_stopping=False, random_state=config.seed,
    )


def walk_forward_scores(state: dict[str, np.ndarray], targets: dict[str, np.ndarray],
                        config: Config = Config()) -> dict[str, object]:
    days_count, names_count = state["eligible"].shape
    score = np.full((days_count, names_count, 2), np.nan, np.float32)
    p_target = np.full_like(score, np.nan)
    chosen_horizon = np.full((days_count, names_count, 2), -1, np.int16)
    windows: list[dict] = []
    max_horizon = max(config.horizons)

    for start in range(config.min_train + config.purge, days_count - max_horizon - 1, config.test_days):
        stop = min(start + config.test_days, days_count - max_horizon - 1)
        train_stop = start - config.purge
        calibration_start = train_stop - config.calibration_days
        model_stop = calibration_start - config.purge
        model_start = max(60, train_stop - config.max_train)
        train_idx = _row_index(state, targets, model_start, model_stop)
        cal_idx = _row_index(state, targets, calibration_start, train_stop)
        if len(train_idx[0]) > config.max_rows:
            train_idx = tuple(values[-config.max_rows:] for values in train_idx)
        x_train = feature_rows(state, *train_idx)
        x_cal = feature_rows(state, *cal_idx)
        finite_train = np.isfinite(x_train).all(axis=1)
        finite_cal = np.isfinite(x_cal).all(axis=1)
        train_idx = tuple(values[finite_train] for values in train_idx)
        cal_idx = tuple(values[finite_cal] for values in cal_idx)
        x_train, x_cal = x_train[finite_train], x_cal[finite_cal]
        if len(x_train) < 5000 or len(x_cal) < 1000:
            continue

        test_day, test_symbol = np.where(state["eligible"][start:stop])
        test_day += start
        test_day = np.repeat(test_day, 2)
        test_symbol = np.repeat(test_symbol, 2)
        test_side = np.tile(np.array([1, -1], np.int8), len(test_day) // 2)
        x_test = feature_rows(state, test_day, test_symbol, test_side)
        finite_test = np.isfinite(x_test).all(axis=1)
        test_day, test_symbol, test_side = test_day[finite_test], test_symbol[finite_test], test_side[finite_test]
        x_test = x_test[finite_test]
        side_index = (test_side < 0).astype(int)
        diagnostics = {}

        for horizon_index, horizon in enumerate(config.horizons):
            y_train, label_train = _values(targets, train_idx, horizon_index)
            y_cal, label_cal = _values(targets, cal_idx, horizon_index)
            probability_model, utility_model = _classifier(config), _regressor(config)
            probability_model.fit(x_train, label_train)
            utility_model.fit(x_train, y_train)
            raw_cal = probability_model.predict_proba(x_cal)[:, 1]
            calibrator = IsotonicRegression(out_of_bounds="clip").fit(raw_cal, label_cal)
            calibrated_cal = calibrator.predict(raw_cal)
            residual_mad = float(np.median(np.abs(y_cal - utility_model.predict(x_cal))))
            probability = calibrator.predict(probability_model.predict_proba(x_test)[:, 1])
            conservative_rate = (utility_model.predict(x_test) - 0.25 * residual_mad) / horizon
            current = score[test_day, test_symbol, side_index]
            replace = ~np.isfinite(current) | (conservative_rate > current)
            rows = (test_day[replace], test_symbol[replace], side_index[replace])
            score[rows] = conservative_rate[replace]
            p_target[rows] = probability[replace]
            chosen_horizon[rows] = horizon
            diagnostics[str(horizon)] = {
                "calibration_ece": _ece(calibrated_cal, label_cal),
                "calibration_target_rate": float(np.mean(label_cal)),
                "residual_mad_log_payoff": residual_mad,
            }
        windows.append({
            "start_day_ms": int(state["day_ms"][start]), "end_day_ms": int(state["day_ms"][stop - 1]),
            "training_rows": int(len(x_train)), "calibration_rows": int(len(x_cal)),
            "horizons": diagnostics,
        })
    return {"score": score, "p_target": p_target, "chosen_horizon": chosen_horizon, "windows": windows}


def _close_trade(position: dict, day: int, price: float, reason: str, balance: float,
                 state: dict[str, np.ndarray], targets: dict[str, np.ndarray],
                 config: Config) -> tuple[float, dict]:
    held = day - position["entry_day"] + 1
    raw = position["side"] * (price / position["entry_price"] - 1) if np.isfinite(price) else -1.0
    net = max(-1.0, raw - config.round_trip_cost - config.funding_per_day * held)
    pnl = position["notional"] * net
    balance += pnl
    horizon_index = config.horizons.index(position["chosen_horizon"])
    forecast_target = bool(targets["target"][position["decision"], position["symbol_index"],
                                              position["side_index"], horizon_index])
    trade = {
        "decision_day_ms": int(state["day_ms"][position["decision"]]),
        "entry_day_ms": int(state["day_ms"][position["entry_day"]]),
        "exit_day_ms": int(state["day_ms"][day]), "symbol": position["symbol"],
        "side": str(SIDE_NAMES[position["side_index"]]), "outcome": reason, "held_days": held,
        "net_return": net, "notional": position["notional"], "pnl": pnl,
        "score": position["score"], "p_target": position["p_target"],
        "chosen_horizon": position["chosen_horizon"], "forecast_target_outcome": forecast_target,
        "forced": reason == "GROSS_GUARD",
    }
    return balance, trade


def replay(scores: dict[str, object], targets: dict[str, np.ndarray], panel: dict[str, np.ndarray],
           state: dict[str, np.ndarray], config: Config = Config()) -> dict[str, object]:
    score, probability = np.asarray(scores["score"]), np.asarray(scores["p_target"])
    chosen_horizon = np.asarray(scores["chosen_horizon"])
    open_, high = np.asarray(panel["open"], float), np.asarray(panel["high"], float)
    low, close = np.asarray(panel["low"], float), np.asarray(panel["close"], float)
    days_count, names_count = close.shape
    first_score = int(np.flatnonzero(np.isfinite(score).any(axis=(1, 2)))[0])
    equity = np.full(days_count, np.nan)
    equity[:first_score + 1] = 1.0
    daily_gross = np.zeros(days_count)
    balance, active, trades, forced_reductions = 1.0, [], [], 0

    for day in range(first_score + 1, days_count):
        decision = day - 1
        exited_symbols = set()
        survivors = []
        for position in active:
            symbol, side_index = position["symbol_index"], position["side_index"]
            age = day - position["entry_day"]
            o = open_[day, symbol]
            stop_price = position["entry_price"] * (1 - config.catastrophic_stop) if position["side"] > 0 \
                else position["entry_price"] * (1 + config.catastrophic_stop)
            gap_stop = np.isfinite(o) and ((position["side"] > 0 and o <= stop_price) or
                                           (position["side"] < 0 and o >= stop_price))
            same_score = score[decision, symbol, side_index]
            other_index = 1 - side_index
            opposite = (np.isfinite(score[decision, symbol, other_index]) and
                        score[decision, symbol, other_index] >= config.score_hurdle and
                        probability[decision, symbol, other_index] >= config.probability_hurdle and
                        score[decision, symbol, other_index] > same_score)
            invalid = age >= config.min_hold and (not np.isfinite(same_score) or same_score <= 0 or opposite)
            expired = age >= config.max_hold
            if gap_stop or invalid or expired:
                reason = "CATASTROPHIC_GAP" if gap_stop else ("STATE_INVALIDATION" if invalid else "MAX_HOLD")
                balance, trade = _close_trade(position, day, o, reason, balance, state, targets, config)
                trades.append(trade)
                exited_symbols.add(symbol)
            else:
                survivors.append(position)
        active = survivors

        previous_equity = float(equity[day - 1])
        active_symbols = {position["symbol_index"] for position in active}
        active_notional = sum(position["notional"] for position in active)
        candidates = []
        for symbol in range(names_count):
            if symbol in active_symbols or symbol in exited_symbols or not np.isfinite(open_[day, symbol]):
                continue
            values = score[decision, symbol]
            if not np.isfinite(values).any():
                continue
            side_index = int(np.nanargmax(values))
            value = float(values[side_index])
            prob = float(probability[decision, symbol, side_index])
            if value >= config.score_hurdle and prob >= config.probability_hurdle:
                candidates.append((value, symbol, side_index, prob))
        candidates.sort(key=lambda item: (-item[0], item[1]))
        for value, symbol, side_index, prob in candidates:
            if len(active) >= config.max_positions:
                break
            room = max(0.0, config.entry_gross_cap * previous_equity - active_notional)
            notional = min(config.slice_fraction * previous_equity, room)
            if notional <= 1e-12 or previous_equity <= 0:
                break
            side = 1 if side_index == 0 else -1
            active.append({
                "decision": decision, "entry_day": day, "symbol_index": symbol,
                "symbol": str(state["symbols"][symbol]), "side_index": side_index, "side": side,
                "entry_price": float(open_[day, symbol]), "notional": float(notional),
                "score": value, "p_target": prob,
                "chosen_horizon": int(chosen_horizon[decision, symbol, side_index]),
            })
            active_notional += notional

        survivors = []
        for position in active:
            symbol = position["symbol_index"]
            stop_price = position["entry_price"] * (1 - config.catastrophic_stop) if position["side"] > 0 \
                else position["entry_price"] * (1 + config.catastrophic_stop)
            missing = not np.isfinite((high[day, symbol], low[day, symbol], close[day, symbol])).all()
            intraday_stop = ((position["side"] > 0 and low[day, symbol] <= stop_price) or
                             (position["side"] < 0 and high[day, symbol] >= stop_price)) if not missing else False
            if missing or intraday_stop:
                price = np.nan if missing else stop_price
                reason = "DELIST" if missing else "CATASTROPHIC_STOP"
                balance, trade = _close_trade(position, day, price, reason, balance, state, targets, config)
                trades.append(trade)
            else:
                survivors.append(position)
        active = survivors

        def marked() -> tuple[float, float]:
            unreal, exposure = 0.0, 0.0
            for position in active:
                price = close[day, position["symbol_index"]]
                ratio = price / position["entry_price"]
                unreal += position["notional"] * position["side"] * (ratio - 1)
                exposure += position["notional"] * ratio
            return balance + unreal, exposure

        marked_equity, exposure = marked()
        while active and marked_equity > 0 and exposure / marked_equity > 1.0 + 1e-12:
            position = min(active, key=lambda item: (item["score"], item["symbol_index"]))
            active.remove(position)
            balance, trade = _close_trade(position, day, close[day, position["symbol_index"]],
                                          "GROSS_GUARD", balance, state, targets, config)
            trades.append(trade)
            forced_reductions += 1
            marked_equity, exposure = marked()
        if day == days_count - 1 and active:
            for position in list(active):
                balance, trade = _close_trade(position, day, close[day, position["symbol_index"]],
                                              "END_OF_DATA", balance, state, targets, config)
                trades.append(trade)
            active = []
            marked_equity, exposure = balance, 0.0
        equity[day] = marked_equity
        daily_gross[day] = exposure / marked_equity if marked_equity > 0 else np.inf
    return {"equity": equity, "daily_gross": daily_gross, "trades": trades,
            "first_score_day": first_score, "forced_reductions": forced_reductions}


def reliability(trades: list[dict]) -> dict[str, object]:
    ordered = sorted(trades, key=lambda trade: (trade["p_target"], trade["decision_day_ms"], trade["symbol"]))
    buckets = []
    for index, bucket in enumerate(np.array_split(np.asarray(ordered, dtype=object), 5)):
        values = list(bucket)
        if not values:
            continue
        buckets.append({
            "quintile": index + 1, "trades": len(values),
            "mean_probability": float(np.mean([item["p_target"] for item in values])),
            "observed_target_rate": float(np.mean([item["forecast_target_outcome"] for item in values])),
            "mean_adaptive_net_return_pct": float(np.mean([item["net_return"] for item in values]) * 100),
        })
    rates = [bucket["observed_target_rate"] for bucket in buckets]
    monotone = len(rates) == 5 and all(a <= b + 1e-12 for a, b in zip(rates[:-1], rates[1:]))
    return {"buckets": buckets, "monotone": monotone}


def _window_stability(metrics: dict[str, object], result: dict[str, object],
                      state: dict[str, np.ndarray], windows: list[dict]) -> None:
    equity = np.asarray(result["equity"], float)
    out = []
    for window in windows:
        start = int(np.searchsorted(state["day_ms"], window["start_day_ms"]))
        stop = int(np.searchsorted(state["day_ms"], window["end_day_ms"], side="right"))
        segment = equity[start:stop]
        segment = segment[np.isfinite(segment)]
        multiple = float(segment[-1] / segment[0]) if len(segment) > 1 and segment[0] else 1.0
        item = {**window, "equity_multiple": multiple, "positive": bool(multiple > 1)}
        out.append(item)
    metrics["walk_forward_windows"] = out
    metrics["positive_window_fraction"] = float(np.mean([item["positive"] for item in out])) if out else 0.0


def gates(metrics: dict[str, object], stress: dict[str, object], reliability_result: dict[str, object]) -> dict[str, object]:
    serious = {
        "geometric_growth_at_least_50pct": metrics["geometric_annual_equity_multiple"] >= 1.5,
        "sharpe_at_least_1_25": metrics["sharpe"] >= 1.25,
        "drawdown_at_most_25pct": metrics["max_drawdown_pct"] <= 25,
        "both_halves_positive": metrics["first_half_multiple"] > 1 and metrics["second_half_multiple"] > 1,
        "positive_windows_at_least_75pct": metrics["positive_window_fraction"] >= 0.75,
        "trades_per_year_at_least_100": metrics["trades_per_effective_year"] >= 100,
        "top_symbol_at_most_15pct": metrics["top_symbol_absolute_pnl_share"] <= 0.15,
        "top_five_at_most_40pct": metrics["top_five_absolute_pnl_share"] <= 0.40,
        "ruin_probability_zero": metrics["ruin_50pct_probability"] == 0,
        "cost_stress_positive": stress["geometric_annual_equity_multiple"] > 1,
        "probability_reliability_monotone": reliability_result["monotone"],
    }
    frontier = {
        "annual_multiple_at_least_10": metrics["geometric_annual_equity_multiple"] >= 10,
        "median_rolling_365_at_least_10": (metrics["median_rolling_365_multiple"] or 0) >= 10,
        "minimum_rolling_365_at_least_1": (metrics["minimum_rolling_365_multiple"] or 0) >= 1,
        "serious_gate_pass": all(serious.values()),
    }
    return {"serious": serious, "serious_pass": all(serious.values()),
            "frontier": frontier, "frontier_pass": all(frontier.values())}


def run_campaign(panel: dict[str, np.ndarray], config: Config = Config()) -> dict[str, object]:
    state = causal_state(panel, config)
    add_price_distances(state, panel)
    targets = forward_targets(panel, state, config)
    scores = walk_forward_scores(state, targets, config)
    result = replay(scores, targets, panel, state, config)
    metrics = economic_metrics(result, scores["windows"], config)
    metrics["uncapped_trade_net_ge10_rate"] = float(np.mean(
        [trade["net_return"] >= 0.10 for trade in result["trades"]])) if result["trades"] else None
    metrics["target_rate"] = None  # there is deliberately no target exit in G016
    _window_stability(metrics, result, state, scores["windows"])
    reliability_result = reliability(result["trades"])
    stress_config = Config(**{**vars(config), "round_trip_cost": 84e-4, "funding_per_day": 2e-4})
    stress_result = replay(scores, targets, panel, state, stress_config)
    stress = economic_metrics(stress_result, scores["windows"], stress_config)
    stress["uncapped_trade_net_ge10_rate"] = float(np.mean(
        [trade["net_return"] >= 0.10 for trade in stress_result["trades"]])) if stress_result["trades"] else None
    stress["target_rate"] = None
    _window_stability(stress, stress_result, state, scores["windows"])
    scored_from = config.min_train + config.purge
    substrate = {}
    for horizon_index, horizon in enumerate(config.horizons):
        mask = np.repeat(state["eligible"][scored_from:-max(config.horizons) - 1, :, None], 2, axis=2)
        values = targets["target"][scored_from:-max(config.horizons) - 1, :, :, horizon_index]
        substrate[str(horizon)] = {"eligible_side_rows": int(mask.sum()),
                                   "unconditional_target_rate": float(np.mean(values[mask]))}
    return {
        "substrate": substrate, "candidate": metrics, "cost_stress": stress,
        "reliability": reliability_result, "gates": gates(metrics, stress, reliability_result),
        "model_windows": scores["windows"], "feature_names": FEATURE_NAMES,
        "trades": result["trades"], "stress_trades": stress_result["trades"],
    }


__all__ = ["Config", "forward_targets", "walk_forward_scores", "replay", "run_campaign", "load_panel"]
