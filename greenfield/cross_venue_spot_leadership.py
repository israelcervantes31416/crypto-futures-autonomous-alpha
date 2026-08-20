"""G018 external spot-leadership challenger on DEVELOPMENT only."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from greenfield.first_passage_distributional import add_price_distances, causal_state
from greenfield.oi_participation_trend import (
    Config, _metrics, add_sensor_state, gates, load_b33_daily, paired_bootstrap,
    sensor_feature_rows, walk_forward_variant,
)
from greenfield.uncapped_trend_survival import forward_targets, reliability, replay


CROSS_FEATURE_NAMES = (
    "side_coinbase_minus_binance_return_1d", "side_coinbase_minus_binance_return_3d",
    "side_coinbase_minus_binance_return_7d", "side_cross_venue_price_premium",
    "side_cross_venue_premium_change_3d", "coinbase_dollar_volume_shock_20d",
    "log_spot_perp_volume_ratio", "spot_perp_volume_ratio_change_3d",
    "spot_perp_volume_ratio_change_7d", "side_oi_minus_spot_volume_growth_7d",
)


def _lagdiff(x: np.ndarray, lag: int) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=float)
    out[lag:] = x[lag:] - x[:-lag]
    return out


def _rolling_mean_std(x: np.ndarray, window: int) -> tuple[np.ndarray, np.ndarray]:
    mean, std = np.full_like(x, np.nan), np.full_like(x, np.nan)
    for day in range(window - 1, len(x)):
        values = x[day - window + 1:day + 1]
        enough = np.isfinite(values).sum(axis=0) == window
        mean[day, enough] = np.mean(values[:, enough], axis=0)
        std[day, enough] = np.std(values[:, enough], axis=0)
    return mean, std


def add_coinbase_state(state: dict[str, np.ndarray], panel: dict[str, np.ndarray],
                       coinbase_root: Path) -> None:
    days, symbols = state["day_ms"], state["symbols"]
    shape = state["eligible"].shape
    spot_close, spot_volume = np.full(shape, np.nan), np.full(shape, np.nan)
    day_lookup = {int(value): index for index, value in enumerate(days)}
    for symbol_index, symbol in enumerate(symbols):
        product = str(symbol).removesuffix("USDT")
        path = Path(coinbase_root) / f"{product}USD.npz"
        if not path.exists():
            continue
        with np.load(path, allow_pickle=False) as z:
            for row, day_value in enumerate(z["day_ms"]):
                day_index = day_lookup.get(int(day_value))
                if day_index is not None:
                    spot_close[day_index, symbol_index] = float(z["close"][row])
                    spot_volume[day_index, symbol_index] = float(z["volume_base"][row] * z["close"][row])
    log_spot = np.where(spot_close > 0, np.log(spot_close), np.nan)
    log_perp = np.where(np.asarray(panel["close"]) > 0, np.log(panel["close"]), np.nan)
    for lag in (1, 3, 7):
        state[f"venue_divergence_{lag}"] = _lagdiff(log_spot, lag) - _lagdiff(log_perp, lag)
    state["venue_premium"] = spot_close / np.asarray(panel["close"], float) - 1
    state["venue_premium_change_3"] = _lagdiff(state["venue_premium"], 3)
    log_spot_volume = np.where(spot_volume > 0, np.log(spot_volume), np.nan)
    mean20, std20 = _rolling_mean_std(log_spot_volume, 20)
    state["spot_volume_shock"] = (log_spot_volume - mean20) / np.where(std20 > 0, std20, np.nan)
    perp_volume = np.asarray(panel["quote_volume"], float)
    state["log_spot_perp_ratio"] = np.log(spot_volume / np.where(perp_volume > 0, perp_volume, np.nan))
    state["spot_perp_ratio_change_3"] = _lagdiff(state["log_spot_perp_ratio"], 3)
    state["spot_perp_ratio_change_7"] = _lagdiff(state["log_spot_perp_ratio"], 7)
    state["spot_volume_change_7"] = _lagdiff(log_spot_volume, 7)
    cross_fields = [state[f"venue_divergence_{lag}"] for lag in (1, 3, 7)] + [
        state["venue_premium"], state["venue_premium_change_3"], state["spot_volume_shock"],
        state["log_spot_perp_ratio"], state["spot_perp_ratio_change_3"],
        state["spot_perp_ratio_change_7"], state["spot_volume_change_7"],
    ]
    ready = np.logical_and.reduce([np.isfinite(values) for values in cross_fields])
    state["eligible"] &= ready


def cross_feature_rows(state: dict[str, np.ndarray], days: np.ndarray, symbols: np.ndarray,
                       sides: np.ndarray) -> np.ndarray:
    base = sensor_feature_rows(state, days, symbols, sides)
    d, n, side = np.asarray(days), np.asarray(symbols), np.asarray(sides, float)
    value = lambda name: state[name][d, n]
    extra = np.column_stack((
        side * value("venue_divergence_1"), side * value("venue_divergence_3"),
        side * value("venue_divergence_7"), side * value("venue_premium"),
        side * value("venue_premium_change_3"), value("spot_volume_shock"),
        value("log_spot_perp_ratio"), value("spot_perp_ratio_change_3"),
        value("spot_perp_ratio_change_7"), side * (value("oi_change_7") - value("spot_volume_change_7")),
    )).astype(np.float32)
    return np.column_stack((base, extra)).astype(np.float32)


def run_campaign(panel: dict[str, np.ndarray], coinbase_root: Path,
                 config: Config = Config()) -> dict[str, object]:
    state = causal_state(panel, config)
    add_price_distances(state, panel)
    add_sensor_state(state, panel)
    add_coinbase_state(state, panel, coinbase_root)
    targets = forward_targets(panel, state, config)
    base_scores = walk_forward_variant(state, targets, True, config,
                                       row_builder_override=sensor_feature_rows)
    cross_scores = walk_forward_variant(state, targets, True, config,
                                        row_builder_override=cross_feature_rows)
    base_result = replay(base_scores, targets, panel, state, config)
    cross_result = replay(cross_scores, targets, panel, state, config)
    base = _metrics(base_result, state, base_scores["windows"], config)
    cross = _metrics(cross_result, state, cross_scores["windows"], config)
    cross_reliability = reliability(cross_result["trades"])
    stress_config = Config(**{**vars(config), "round_trip_cost": 84e-4, "funding_per_day": 2e-4})
    stress_result = replay(cross_scores, targets, panel, state, stress_config)
    stress = _metrics(stress_result, state, cross_scores["windows"], stress_config)
    bootstrap = paired_bootstrap(cross_result, base_result, config.seed)
    return {
        "coverage": {"eligible_symbol_days": int(state["eligible"].sum()),
                     "symbols_with_coverage": int(np.sum(state["eligible"].any(axis=0)))},
        "base": base, "cross_venue": cross, "cost_stress": stress,
        "reliability": cross_reliability, "paired_bootstrap": bootstrap,
        "gates": gates(cross, base, stress, cross_reliability, bootstrap),
        "base_model_windows": base_scores["windows"], "cross_model_windows": cross_scores["windows"],
        "cross_feature_names": CROSS_FEATURE_NAMES,
        "base_trades": base_result["trades"], "cross_trades": cross_result["trades"],
        "stress_trades": stress_result["trades"],
    }


__all__ = ["add_coinbase_state", "cross_feature_rows", "run_campaign", "load_b33_daily", "Config"]

