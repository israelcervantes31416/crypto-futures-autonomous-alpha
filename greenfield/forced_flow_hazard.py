"""Frozen G026 causal direct-liquidation hazard learner."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from greenfield.coinm_forced_flow import Config, _bootstrap_lower_mean_log, replay


HOUR = 12
DAY = 288
TARGET_BARS = 6 * HOUR
PURGE_BARS = TARGET_BARS
CALIBRATION_BARS = 14 * DAY
TEST_BARS = 30 * DAY
MINIMUM_HISTORY_BARS = 60 * DAY
COOLDOWN_BARS = 12 * HOUR
QUANTILES = (0.990, 0.995, 0.999)
HOLDINGS = (6 * HOUR, 12 * HOUR, 24 * HOUR)
PRICE_VOLUME_FEATURES = (0, 1, 2, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 19)


@dataclass
class HazardRows:
    x: np.ndarray
    bars: np.ndarray
    symbols: np.ndarray
    labels: np.ndarray
    feature_names: tuple[str, ...]


def _rolling_sum(values: np.ndarray, window: int) -> np.ndarray:
    cumulative = np.vstack((np.zeros((1, values.shape[1])), np.nancumsum(np.nan_to_num(values), axis=0)))
    out = np.full_like(values, np.nan, dtype=float)
    out[window - 1:] = cumulative[window:] - cumulative[:-window]
    return out


def _first_arrival_labels(decision_bars: np.ndarray, symbols: np.ndarray,
                          forced_events: list[dict]) -> np.ndarray:
    by_symbol: dict[int, list[tuple[int, int]]] = {}
    for event in forced_events:
        by_symbol.setdefault(int(event["symbol"]), []).append(
            (int(event["bar"]), int(event["forced_direction"])),
        )
    for items in by_symbol.values():
        items.sort()
    labels = np.zeros(len(decision_bars), np.int8)
    for index, (bar, symbol) in enumerate(zip(decision_bars, symbols)):
        items = by_symbol.get(int(symbol), [])
        if not items:
            continue
        event_bars = np.fromiter((item[0] for item in items), np.int64)
        cursor = int(np.searchsorted(event_bars, int(bar), side="right"))
        if cursor >= len(items) or items[cursor][0] > int(bar) + TARGET_BARS:
            continue
        first_bar = items[cursor][0]
        directions = {direction for event_bar, direction in items[cursor:] if event_bar == first_bar}
        if len(directions) == 1:
            labels[index] = 1 if directions.pop() > 0 else 2
    return labels


def build_hazard_rows(panel: dict[str, np.ndarray], forced_events: list[dict]) -> HazardRows:
    grid = np.asarray(panel["grid_ms"], np.int64)
    open_, high, low, close = (np.asarray(panel[name], float) for name in ("open", "high", "low", "close"))
    volume, oi, funding = (
        np.asarray(panel["quote_volume"], float), np.asarray(panel["open_interest"], float),
        np.asarray(panel["funding"], float),
    )
    with np.errstate(divide="ignore", invalid="ignore"):
        log_close = np.where(close > 0, np.log(close), np.nan)
        log_oi = np.where(oi > 0, np.log(oi), np.nan)
    ret5 = np.full_like(log_close, np.nan)
    ret5[1:] = log_close[1:] - log_close[:-1]
    rv1 = np.sqrt(_rolling_sum(ret5**2, HOUR))
    rv24 = np.sqrt(_rolling_sum(ret5**2, DAY))
    volume1 = _rolling_sum(volume, HOUR)
    past_volume_mean = pd.DataFrame(volume1).shift(HOUR).rolling(24 * HOUR, min_periods=24 * HOUR).mean().to_numpy()
    past_high = pd.DataFrame(high).rolling(DAY, min_periods=DAY).max().to_numpy()
    past_low = pd.DataFrame(low).rolling(DAY, min_periods=DAY).min().to_numpy()
    decision_points = np.flatnonzero(grid % 3_600_000 == 3_300_000)
    decision_points = decision_points[decision_points >= DAY]
    rows, bars, symbol_rows = [], [], []
    for t in decision_points:
        r1 = log_close[t] - log_close[t - HOUR]
        r6 = log_close[t] - log_close[t - 6 * HOUR]
        r24 = log_close[t] - log_close[t - DAY]
        oi1 = log_oi[t] - log_oi[t - HOUR]
        oi6 = log_oi[t] - log_oi[t - 6 * HOUR]
        oi24 = log_oi[t] - log_oi[t - DAY]
        with np.errstate(divide="ignore", invalid="ignore"):
            volume_shock = np.log(volume1[t] / past_volume_mean[t])
            compression = np.log(rv1[t] / rv24[t])
            distance_high = close[t] / past_high[t] - 1
            distance_low = close[t] / past_low[t] - 1
        cross = (
            np.nanmedian(r1), np.nanmedian(r6), np.nanmedian(oi1), np.nanmedian(oi6),
            np.nanstd(r1), np.nanmean(oi1 > 0),
        )
        hour = int((grid[t] // 3_600_000) % 24)
        common = (np.sin(2 * np.pi * hour / 24), np.cos(2 * np.pi * hour / 24), *cross)
        matrix = np.column_stack((
            r1, r6, r24, oi1, oi6, oi24, volume_shock, rv1[t], rv24[t], compression,
            distance_high, distance_low, funding[t],
            np.full(close.shape[1], common[0]), np.full(close.shape[1], common[1]),
            np.full(close.shape[1], common[2]), np.full(close.shape[1], common[3]),
            np.full(close.shape[1], common[4]), np.full(close.shape[1], common[5]),
            np.full(close.shape[1], common[6]), np.full(close.shape[1], common[7]),
        ))
        finite = np.isfinite(matrix).all(axis=1)
        if finite.any():
            rows.append(matrix[finite])
            selected = np.flatnonzero(finite)
            bars.append(np.full(len(selected), t, np.int32))
            symbol_rows.append(selected.astype(np.int16))
    x = np.vstack(rows).astype(np.float32)
    bar_values = np.concatenate(bars)
    symbol_values = np.concatenate(symbol_rows)
    labels = _first_arrival_labels(bar_values, symbol_values, forced_events)
    names = (
        "return_1h", "return_6h", "return_24h", "oi_change_1h", "oi_change_6h",
        "oi_change_24h", "volume_log_shock_24h", "rv_1h", "rv_24h",
        "volatility_compression", "distance_past_24h_high", "distance_past_24h_low",
        "realized_funding", "hour_sin", "hour_cos", "market_return_1h",
        "market_return_6h", "market_oi_change_1h", "market_oi_change_6h",
        "return_dispersion_1h", "fraction_positive_oi_1h",
    )
    return HazardRows(x=x, bars=bar_values, symbols=symbol_values, labels=labels, feature_names=names)


def _fit_models(x: np.ndarray, labels: np.ndarray, seed: int) -> tuple[HistGradientBoostingClassifier | None, HistGradientBoostingClassifier | None]:
    models = []
    for target in (1, 2):
        y = labels == target
        positives, negatives = int(y.sum()), int((~y).sum())
        if positives == 0 or negatives == 0:
            models.append(None)
            continue
        weight = min(20.0, negatives / positives)
        sample_weight = np.where(y, weight, 1.0)
        model = HistGradientBoostingClassifier(
            learning_rate=0.05, max_iter=100, max_leaf_nodes=15,
            min_samples_leaf=100, l2_regularization=10,
            early_stopping=False, random_state=seed,
        )
        model.fit(x, y.astype(np.int8), sample_weight=sample_weight)
        models.append(model)
    return models[0], models[1]


def _scores(models: tuple[HistGradientBoostingClassifier | None, HistGradientBoostingClassifier | None],
            x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    probabilities = []
    for model in models:
        probabilities.append(np.zeros(len(x)) if model is None else model.predict_proba(x)[:, 1])
    up, down = probabilities
    score = np.maximum(up, down)
    direction = np.where(up > down, 1, np.where(down > up, -1, 0)).astype(np.int8)
    return score, direction


def _signals(bars: np.ndarray, symbols: np.ndarray, scores: np.ndarray, directions: np.ndarray,
             threshold: float, holding: int, aggressive_threshold: float,
             resolved_before: int | None = None) -> list[dict]:
    order = np.lexsort((symbols, bars))
    last_entry: dict[int, int] = {}
    schedule = []
    for index in order:
        bar, symbol, side = int(bars[index]), int(symbols[index]), int(directions[index])
        entry = bar + 1
        if side == 0 or scores[index] < threshold:
            continue
        if resolved_before is not None and entry + holding >= resolved_before:
            continue
        if entry - last_entry.get(symbol, -10**9) < COOLDOWN_BARS:
            continue
        last_entry[symbol] = entry
        schedule.append({
            "bar": bar, "entry_bar": entry, "symbol": symbol, "side": side,
            "holding_bars": holding, "score": float(scores[index]),
            "aggressive": bool(scores[index] >= aggressive_threshold),
        })
    return schedule


def run_hazard_variant(rows: HazardRows, panel: dict[str, np.ndarray], config: Config,
                       feature_indices: tuple[int, ...] | None = None) -> dict[str, object]:
    features = np.arange(rows.x.shape[1]) if feature_indices is None else np.asarray(feature_indices)
    total_bars = len(panel["grid_ms"])
    first_test = MINIMUM_HISTORY_BARS + PURGE_BARS
    schedule = []
    windows = []
    classification = {"rows": 0, "up_true": 0, "down_true": 0, "predicted": 0, "correct": 0}
    last_global: dict[int, int] = {}
    for window_id, start in enumerate(range(first_test, total_bars, TEST_BARS)):
        stop = min(start + TEST_BARS, total_bars)
        cutoff = start - PURGE_BARS
        calibration_start = cutoff - CALIBRATION_BARS
        fit_mask = rows.bars + TARGET_BARS < calibration_start
        calibration_mask = (
            (rows.bars >= calibration_start) & (rows.bars + TARGET_BARS < cutoff)
        )
        test_mask = (rows.bars >= start) & (rows.bars < stop)
        if fit_mask.sum() == 0 or calibration_mask.sum() == 0 or test_mask.sum() == 0:
            continue
        models = _fit_models(rows.x[fit_mask][:, features], rows.labels[fit_mask], config.seed + window_id)
        calibration_scores, calibration_directions = _scores(models, rows.x[calibration_mask][:, features])
        thresholds = {quantile: float(np.quantile(calibration_scores, quantile)) for quantile in QUANTILES}
        aggressive_threshold = thresholds[0.999]
        choices = []
        cal_bars, cal_symbols = rows.bars[calibration_mask], rows.symbols[calibration_mask]
        for quantile in QUANTILES:
            for holding in HOLDINGS:
                cal_schedule = _signals(
                    cal_bars, cal_symbols, calibration_scores, calibration_directions,
                    thresholds[quantile], holding, aggressive_threshold, cutoff,
                )
                result = replay(cal_schedule, panel, config, config.cost_round_trip)
                returns = np.asarray([trade["net_return"] for trade in result["trades"]], float)
                lower = _bootstrap_lower_mean_log(
                    returns, config.seed + 110_000 + window_id * 101 + holding + int(quantile * 1000),
                )
                mean_log = float(np.mean(np.log(np.maximum(1 + returns, 1e-12)))) if len(returns) else -np.inf
                choices.append({
                    "quantile": quantile, "threshold": thresholds[quantile], "holding_bars": holding,
                    "trades": len(returns), "mean_log": mean_log, "lower80": lower,
                })
        eligible = [choice for choice in choices if choice["trades"] >= 20 and choice["lower80"] > 0]
        policy = max(eligible, key=lambda choice: choice["mean_log"]) if eligible else None
        test_scores, test_directions = _scores(models, rows.x[test_mask][:, features])
        test_bars, test_symbols, test_labels = rows.bars[test_mask], rows.symbols[test_mask], rows.labels[test_mask]
        classification["rows"] += len(test_labels)
        classification["up_true"] += int((test_labels == 1).sum())
        classification["down_true"] += int((test_labels == 2).sum())
        selected_count = 0
        if policy is not None:
            candidates = _signals(
                test_bars, test_symbols, test_scores, test_directions,
                policy["threshold"], policy["holding_bars"], aggressive_threshold,
            )
            for event in candidates:
                symbol, entry = int(event["symbol"]), int(event["entry_bar"])
                if entry - last_global.get(symbol, -10**9) < COOLDOWN_BARS:
                    continue
                last_global[symbol] = entry
                event["window_id"] = window_id
                schedule.append(event)
                selected_count += 1
            selected = test_scores >= policy["threshold"]
            predicted = test_directions[selected]
            actual = test_labels[selected]
            classification["predicted"] += len(actual)
            classification["correct"] += int(np.sum(
                ((predicted == 1) & (actual == 1)) | ((predicted == -1) & (actual == 2))
            ))
        windows.append({
            "window_id": window_id, "start_bar": start, "stop_bar": stop,
            "start_ms": int(panel["grid_ms"][start]), "stop_ms": int(panel["grid_ms"][stop - 1]),
            "fit_rows": int(fit_mask.sum()), "calibration_rows": int(calibration_mask.sum()),
            "test_rows": int(test_mask.sum()), "selected_signals": selected_count,
            "policy": policy, "aggressive_threshold": aggressive_threshold,
        })
    return {"schedule": schedule, "windows": windows, "classification": classification}


__all__ = [
    "HazardRows", "PRICE_VOLUME_FEATURES", "build_hazard_rows", "run_hazard_variant",
]
