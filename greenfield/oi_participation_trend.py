"""G017 B33 DEVELOPMENT-only OI participation challenger."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.isotonic import IsotonicRegression

from greenfield.first_passage_distributional import (
    DAY_MS, _ece, add_price_distances, causal_state, economic_metrics, feature_rows,
)
from greenfield.uncapped_trend_survival import (
    _classifier, _regressor, _values, forward_targets, reliability, replay,
)


@dataclass(frozen=True)
class Config:
    min_train: int = 365
    test_days: int = 60
    max_train: int = 545
    purge: int = 31
    calibration_days: int = 120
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


SENSOR_FEATURE_NAMES = (
    "oi_change_1d", "oi_change_3d", "oi_change_7d", "oi_change_14d",
    "oi_acceleration_3v14", "side_price_oi_confirmation", "side_mark_basis",
    "side_mark_basis_change_3d", "side_funding_1d", "side_funding_3d",
    "side_funding_7d", "intraday_realized_vol", "side_close_location",
    "intraday_volume_concentration",
)


def _last_finite(values: np.ndarray) -> float:
    good = np.flatnonzero(np.isfinite(values))
    return float(values[good[-1]]) if len(good) else np.nan


def load_b33_daily(root: Path) -> dict[str, np.ndarray]:
    root = Path(root).resolve()
    if root.name.lower() != "development":
        raise ValueError("G017 refuses every B33 path except the DEVELOPMENT directory")
    files = sorted(root.glob("*.npz"))
    if len(files) != 10:
        raise ValueError(f"expected ten DEVELOPMENT symbols, found {len(files)}")
    first = np.load(files[0], allow_pickle=False)
    days = np.unique((first["grid_ms"] // DAY_MS) * DAY_MS)
    first.close()
    symbols = np.array([path.stem for path in files])
    shape = (len(days), len(symbols))
    fields = {name: np.full(shape, np.nan) for name in
              ("open", "high", "low", "close", "quote_volume", "open_interest",
               "mark", "funding", "intraday_realized_vol", "close_location",
               "volume_concentration")}
    day_lookup = {int(value): index for index, value in enumerate(days)}

    for symbol_index, path in enumerate(files):
        with np.load(path, allow_pickle=False) as z:
            grid_day = (z["grid_ms"] // DAY_MS) * DAY_MS
            unique_days, starts = np.unique(grid_day, return_index=True)
            stops = np.r_[starts[1:], len(grid_day)]
            for day_value, begin, end in zip(unique_days, starts, stops):
                day_index = day_lookup[int(day_value)]
                block = slice(int(begin), int(end))
                o, h, l, c, q = (np.asarray(z[name][block], float)
                                  for name in ("open", "high", "low", "close", "quote_volume"))
                valid_open = np.flatnonzero(np.isfinite(o))
                fields["open"][day_index, symbol_index] = float(o[valid_open[0]]) if len(valid_open) else np.nan
                fields["high"][day_index, symbol_index] = float(np.nanmax(h)) if np.isfinite(h).any() else np.nan
                fields["low"][day_index, symbol_index] = float(np.nanmin(l)) if np.isfinite(l).any() else np.nan
                fields["close"][day_index, symbol_index] = _last_finite(c)
                fields["quote_volume"][day_index, symbol_index] = float(np.nansum(q)) if np.isfinite(q).any() else np.nan
                fields["open_interest"][day_index, symbol_index] = _last_finite(np.asarray(z["open_interest"][block], float))
                fields["mark"][day_index, symbol_index] = _last_finite(np.asarray(z["mark"][block], float))
                valid_close = c[np.isfinite(c) & (c > 0)]
                if len(valid_close) > 1:
                    fields["intraday_realized_vol"][day_index, symbol_index] = float(
                        np.sqrt(np.sum(np.diff(np.log(valid_close)) ** 2)))
                daily_high, daily_low, daily_close = (fields[name][day_index, symbol_index]
                                                       for name in ("high", "low", "close"))
                if np.isfinite((daily_high, daily_low, daily_close)).all() and daily_high > daily_low:
                    fields["close_location"][day_index, symbol_index] = (
                        (daily_close - daily_low) / (daily_high - daily_low) - 0.5)
                positive_q = q[np.isfinite(q) & (q > 0)]
                if len(positive_q) and positive_q.sum() > 0:
                    fields["volume_concentration"][day_index, symbol_index] = float(positive_q.max() / positive_q.sum())
            funding_days = (z["funding_time_ms"] // DAY_MS) * DAY_MS
            for day_value in np.unique(funding_days):
                if int(day_value) in day_lookup:
                    chosen = funding_days == day_value
                    fields["funding"][day_lookup[int(day_value)], symbol_index] = float(
                        np.nansum(np.asarray(z["funding_rate"][chosen], float)))
    fields["funding"] = np.where(np.isfinite(fields["funding"]), fields["funding"], 0.0)
    return {"day_ms": days.astype(np.int64), "symbols": symbols, **fields}


def _lagdiff(x: np.ndarray, lag: int) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=float)
    out[lag:] = x[lag:] - x[:-lag]
    return out


def _rolling_sum(x: np.ndarray, window: int) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=float)
    for day in range(window - 1, len(x)):
        values = x[day - window + 1:day + 1]
        enough = np.isfinite(values).sum(axis=0) == window
        out[day, enough] = np.sum(values[:, enough], axis=0)
    return out


def add_sensor_state(state: dict[str, np.ndarray], panel: dict[str, np.ndarray]) -> None:
    oi = np.asarray(panel["open_interest"], float)
    log_oi = np.where(oi > 0, np.log(oi), np.nan)
    for lag in (1, 3, 7, 14):
        state[f"oi_change_{lag}"] = _lagdiff(log_oi, lag)
    state["oi_acceleration"] = state["oi_change_3"] - (3 / 14) * state["oi_change_14"]
    close, mark = np.asarray(panel["close"], float), np.asarray(panel["mark"], float)
    state["basis"] = mark / close - 1
    state["basis_change_3"] = _lagdiff(state["basis"], 3)
    funding = np.asarray(panel["funding"], float)
    state["funding_1"] = funding
    state["funding_3"] = _rolling_sum(funding, 3)
    state["funding_7"] = _rolling_sum(funding, 7)
    state["intraday_realized_vol"] = np.asarray(panel["intraday_realized_vol"], float)
    state["close_location"] = np.asarray(panel["close_location"], float)
    state["volume_concentration"] = np.asarray(panel["volume_concentration"], float)


def sensor_feature_rows(state: dict[str, np.ndarray], days: np.ndarray, symbols: np.ndarray,
                        sides: np.ndarray) -> np.ndarray:
    base = feature_rows(state, days, symbols, sides)
    d, n, side = np.asarray(days), np.asarray(symbols), np.asarray(sides, float)
    value = lambda name: state[name][d, n]
    extra = np.column_stack((
        value("oi_change_1"), value("oi_change_3"), value("oi_change_7"), value("oi_change_14"),
        value("oi_acceleration"), side * value("mom7") * value("oi_change_7"),
        side * value("basis"), side * value("basis_change_3"), side * value("funding_1"),
        side * value("funding_3"), side * value("funding_7"), value("intraday_realized_vol"),
        side * value("close_location"), value("volume_concentration"),
    )).astype(np.float32)
    return np.column_stack((base, extra)).astype(np.float32)


def _row_index(state: dict[str, np.ndarray], targets: dict[str, np.ndarray], start: int,
               stop: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mask = state["eligible"][start:stop] & np.isfinite(targets["net_return"][start:stop]).all(axis=(2, 3))
    day, symbol = np.where(mask)
    day += start
    return np.repeat(day, 2), np.repeat(symbol, 2), np.tile(np.array([1, -1], np.int8), len(day))


def walk_forward_variant(state: dict[str, np.ndarray], targets: dict[str, np.ndarray],
                         use_sensors: bool, config: Config, row_builder_override=None) -> dict[str, object]:
    days_count, names_count = state["eligible"].shape
    score = np.full((days_count, names_count, 2), np.nan, np.float32)
    p_target = np.full_like(score, np.nan)
    chosen_horizon = np.full((days_count, names_count, 2), -1, np.int16)
    windows = []
    row_builder = row_builder_override or (sensor_feature_rows if use_sensors else feature_rows)
    max_horizon = max(config.horizons)
    for start in range(config.min_train + config.purge, days_count - max_horizon - 1, config.test_days):
        stop = min(start + config.test_days, days_count - max_horizon - 1)
        train_stop = start - config.purge
        calibration_start = train_stop - config.calibration_days
        model_stop = calibration_start - config.purge
        model_start = max(60, train_stop - config.max_train)
        train_idx = _row_index(state, targets, model_start, model_stop)
        cal_idx = _row_index(state, targets, calibration_start, train_stop)
        x_train, x_cal = row_builder(state, *train_idx), row_builder(state, *cal_idx)
        finite_train, finite_cal = np.isfinite(x_train).all(axis=1), np.isfinite(x_cal).all(axis=1)
        train_idx = tuple(values[finite_train] for values in train_idx)
        cal_idx = tuple(values[finite_cal] for values in cal_idx)
        x_train, x_cal = x_train[finite_train], x_cal[finite_cal]
        if len(x_train) < 1000 or len(x_cal) < 500:
            continue
        test_day, test_symbol = np.where(state["eligible"][start:stop])
        test_day += start
        test_day = np.repeat(test_day, 2)
        test_symbol = np.repeat(test_symbol, 2)
        test_side = np.tile(np.array([1, -1], np.int8), len(test_day) // 2)
        x_test = row_builder(state, test_day, test_symbol, test_side)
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
            rate = (utility_model.predict(x_test) - 0.25 * residual_mad) / horizon
            current = score[test_day, test_symbol, side_index]
            replace = ~np.isfinite(current) | (rate > current)
            rows = (test_day[replace], test_symbol[replace], side_index[replace])
            score[rows], p_target[rows], chosen_horizon[rows] = rate[replace], probability[replace], horizon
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
        out.append({**window, "equity_multiple": multiple, "positive": bool(multiple > 1)})
    metrics["walk_forward_windows"] = out
    metrics["positive_window_fraction"] = float(np.mean([item["positive"] for item in out])) if out else 0.0


def _metrics(result: dict[str, object], state: dict[str, np.ndarray], windows: list[dict],
             config: Config) -> dict[str, object]:
    metrics = economic_metrics(result, windows, config)
    metrics["uncapped_trade_net_ge10_rate"] = float(np.mean(
        [trade["net_return"] >= 0.10 for trade in result["trades"]])) if result["trades"] else None
    metrics["target_rate"] = None
    _window_stability(metrics, result, state, windows)
    return metrics


def paired_bootstrap(sensor_result: dict[str, object], base_result: dict[str, object], seed: int,
                     paths: int = 2000, block: int = 20) -> dict[str, float]:
    sensor, base = np.asarray(sensor_result["equity"], float), np.asarray(base_result["equity"], float)
    start = max(int(sensor_result["first_score_day"]), int(base_result["first_score_day"]))
    sensor_log = np.diff(np.log(np.maximum(sensor[start:], 1e-12)))
    base_log = np.diff(np.log(np.maximum(base[start:], 1e-12)))
    good = np.isfinite(sensor_log) & np.isfinite(base_log)
    delta = sensor_log[good] - base_log[good]
    rng = np.random.default_rng(seed)
    samples = np.empty(paths)
    for path in range(paths):
        chosen = []
        while len(chosen) < len(delta):
            origin = int(rng.integers(0, max(1, len(delta) - block + 1)))
            chosen.extend(delta[origin:origin + block])
        samples[path] = np.mean(chosen[:len(delta)])
    return {
        "observed_annual_log_delta_pct": float(np.mean(delta) * 365 * 100),
        "probability_sensors_gt_base": float(np.mean(samples > 0)),
        "ci95_annual_log_delta_pct": [float(np.quantile(samples, 0.025) * 365 * 100),
                                       float(np.quantile(samples, 0.975) * 365 * 100)],
    }


def gates(sensor: dict[str, object], base: dict[str, object], stress: dict[str, object],
          sensor_reliability: dict[str, object], bootstrap: dict[str, float]) -> dict[str, object]:
    sensor_windows = sensor["walk_forward_windows"]
    base_windows = base["walk_forward_windows"]
    wins = sum(s["equity_multiple"] > b["equity_multiple"] for s, b in zip(sensor_windows, base_windows))
    incremental = {
        "growth_beats_base": sensor["geometric_annual_equity_multiple"] > base["geometric_annual_equity_multiple"],
        "sharpe_beats_base": sensor["sharpe"] > base["sharpe"],
        "drawdown_no_worse": sensor["max_drawdown_pct"] <= base["max_drawdown_pct"],
        "es_no_worse": sensor["es95_daily_pct"] >= base["es95_daily_pct"],
        "wins_at_least_four_windows": wins >= 4,
        "bootstrap_probability_at_least_095": bootstrap["probability_sensors_gt_base"] >= 0.95,
    }
    serious = {
        "geometric_growth_at_least_50pct": sensor["geometric_annual_equity_multiple"] >= 1.5,
        "sharpe_at_least_1_25": sensor["sharpe"] >= 1.25,
        "drawdown_at_most_25pct": sensor["max_drawdown_pct"] <= 25,
        "both_halves_positive": sensor["first_half_multiple"] > 1 and sensor["second_half_multiple"] > 1,
        "positive_windows_at_least_75pct": sensor["positive_window_fraction"] >= 0.75,
        "trades_per_year_at_least_50": sensor["trades_per_effective_year"] >= 50,
        "top_symbol_at_most_15pct": sensor["top_symbol_absolute_pnl_share"] <= 0.15,
        "top_five_at_most_40pct": sensor["top_five_absolute_pnl_share"] <= 0.40,
        "ruin_probability_zero": sensor["ruin_50pct_probability"] == 0,
        "stress_positive": stress["geometric_annual_equity_multiple"] > 1,
        "reliability_monotone": sensor_reliability["monotone"],
    }
    frontier = {
        "annual_multiple_at_least_10": sensor["geometric_annual_equity_multiple"] >= 10,
        "median_rolling_365_at_least_10": (sensor["median_rolling_365_multiple"] or 0) >= 10,
        "minimum_rolling_365_at_least_1": (sensor["minimum_rolling_365_multiple"] or 0) >= 1,
        "serious_pass": all(serious.values()),
    }
    return {"incremental": incremental, "incremental_pass": all(incremental.values()),
            "window_wins": wins, "serious": serious, "serious_pass": all(serious.values()),
            "frontier": frontier, "frontier_pass": all(frontier.values())}


def run_campaign(panel: dict[str, np.ndarray], config: Config = Config()) -> dict[str, object]:
    state = causal_state(panel, config)
    add_price_distances(state, panel)
    add_sensor_state(state, panel)
    targets = forward_targets(panel, state, config)
    base_scores = walk_forward_variant(state, targets, False, config)
    sensor_scores = walk_forward_variant(state, targets, True, config)
    base_result = replay(base_scores, targets, panel, state, config)
    sensor_result = replay(sensor_scores, targets, panel, state, config)
    base = _metrics(base_result, state, base_scores["windows"], config)
    sensor = _metrics(sensor_result, state, sensor_scores["windows"], config)
    sensor_reliability = reliability(sensor_result["trades"])
    stress_config = Config(**{**vars(config), "round_trip_cost": 84e-4, "funding_per_day": 2e-4})
    stress_result = replay(sensor_scores, targets, panel, state, stress_config)
    stress = _metrics(stress_result, state, sensor_scores["windows"], stress_config)
    bootstrap = paired_bootstrap(sensor_result, base_result, config.seed)
    return {
        "base": base, "sensors": sensor, "cost_stress": stress,
        "reliability": sensor_reliability, "paired_bootstrap": bootstrap,
        "gates": gates(sensor, base, stress, sensor_reliability, bootstrap),
        "base_model_windows": base_scores["windows"], "sensor_model_windows": sensor_scores["windows"],
        "sensor_feature_names": SENSOR_FEATURE_NAMES,
        "base_trades": base_result["trades"], "sensor_trades": sensor_result["trades"],
        "stress_trades": stress_result["trades"],
    }


__all__ = ["Config", "load_b33_daily", "add_sensor_state", "sensor_feature_rows", "run_campaign"]
