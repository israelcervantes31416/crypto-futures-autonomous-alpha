"""Frozen G023 Coinbase cash participation around direct forced-flow events."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from greenfield.coinm_forced_flow import Config, _bootstrap_lower_mean_log, _nonoverlap_returns


PRODUCTS = ("BTC", "ETH", "SOL", "ADA", "DOGE", "LINK", "AVAX", "LTC")
STALE_BARS = 24 * 12


def load_coinbase_panel(root: Path, panel: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    grid = np.asarray(panel["grid_ms"], np.int64)
    symbols = [str(value) for value in panel["symbols"]]
    shape = (len(grid), len(symbols))
    fields = {name: np.full(shape, np.nan) for name in ("open", "close")}
    for product in PRODUCTS:
        symbol = f"{product}USDT"
        if symbol not in symbols:
            continue
        path = Path(root) / f"{product}USD_5m.npz"
        if not path.exists():
            continue
        symbol_index = symbols.index(symbol)
        with np.load(path, allow_pickle=False) as values:
            event_ms = np.asarray(values["bar_ms"], np.int64)
            indices = np.searchsorted(grid, event_ms)
            valid = indices < len(grid)
            exact = np.zeros(len(indices), bool)
            exact[valid] = grid[indices[valid]] == event_ms[valid]
            valid &= exact
            for name in fields:
                fields[name][indices[valid], symbol_index] = np.asarray(values[name], float)[valid]
    return fields


def add_cash_states(events: list[dict], panel: dict[str, np.ndarray],
                    coinbase: dict[str, np.ndarray], stale_bars: int = 0) -> tuple[list[dict], dict[str, int]]:
    binance_open = np.asarray(panel["open"], float)
    binance_close = np.asarray(panel["close"], float)
    spot_open = np.asarray(coinbase["open"], float)
    spot_close = np.asarray(coinbase["close"], float)
    allowed_indices = {
        index for index, symbol in enumerate(panel["symbols"])
        if str(symbol).removesuffix("USDT") in PRODUCTS
    }
    accepted = []
    diagnostic = {
        "inherited_events_in_fixed_products": 0,
        "cash_complete_events": 0,
        "rejection_fade_events": 0,
        "confirmation_follow_events": 0,
        "flat_events": 0,
    }
    for original in events:
        symbol = int(original["symbol"])
        if symbol not in allowed_indices:
            continue
        diagnostic["inherited_events_in_fixed_products"] += 1
        event = dict(original)
        t = int(event["bar"])
        cash_t = t - stale_bars
        cash_counter_t = t + 1 - stale_bars
        if t < 11 or cash_t < 11 or cash_counter_t >= len(spot_open):
            diagnostic["flat_events"] += 1
            continue
        values = (
            binance_open[t - 11, symbol], binance_close[t, symbol],
            spot_open[cash_t - 11, symbol], spot_close[cash_t, symbol],
            spot_open[cash_counter_t, symbol], spot_close[cash_counter_t, symbol],
        )
        if not np.isfinite(values).all() or min(values[0], values[2], values[4]) <= 0:
            diagnostic["flat_events"] += 1
            continue
        diagnostic["cash_complete_events"] += 1
        direction = int(event["forced_direction"])
        binance_impulse = direction * (values[1] / values[0] - 1)
        cash_impulse = direction * (values[3] / values[2] - 1)
        cash_counter = direction * (values[5] / values[4] - 1)
        ratio = cash_impulse / max(binance_impulse, 1e-12)
        if ratio <= 0.50 and bool(event["absorption"]):
            state, action, boundary = "REJECTION_FADE", "FADE", 0.50
        elif ratio >= 0.80 and cash_counter > 0:
            state, action, boundary = "CONFIRMATION_FOLLOW", "FOLLOW", 0.80
        else:
            diagnostic["flat_events"] += 1
            continue
        diagnostic[f"{state.lower()}_events"] += 1
        accepted.append({
            **event,
            "cash_state": state,
            "action": action,
            "side": direction * (1 if action == "FOLLOW" else -1),
            "binance_impulse": float(binance_impulse),
            "cash_impulse": float(cash_impulse),
            "cash_counter": float(cash_counter),
            "cash_participation_ratio": float(ratio),
            "g023_intensity": float(event["intensity"] * abs(ratio - boundary)),
        })
    return accepted, diagnostic


def learn_cash_schedule(events: list[dict], panel: dict[str, np.ndarray],
                        config: Config) -> tuple[list[dict], list[dict]]:
    bars = len(panel["grid_ms"])
    first_test = config.minimum_training_bars + config.purge_bars
    schedule = []
    windows = []
    for window_id, start in enumerate(range(first_test, bars, config.test_bars)):
        stop = min(start + config.test_bars, bars)
        train_stop = start - config.purge_bars
        training = [event for event in events if event["entry_bar"] < train_stop]
        mapping = {}
        thresholds = {}
        for state in ("REJECTION_FADE", "CONFIRMATION_FOLLOW"):
            group = [event for event in training if event["cash_state"] == state]
            action = "FADE" if state == "REJECTION_FADE" else "FOLLOW"
            choices = []
            for holding in config.holding_bars:
                returns = _nonoverlap_returns(
                    group, action, holding, panel, config.cost_round_trip, config, train_stop,
                )
                lower = _bootstrap_lower_mean_log(
                    returns, config.seed + 70_000 + window_id * 101 + holding,
                )
                mean_log = float(np.mean(np.log(np.maximum(1 + returns, 1e-12)))) if len(returns) else -np.inf
                choices.append({
                    "action": action, "holding_bars": holding, "trades": len(returns),
                    "mean_log": mean_log, "lower80": lower,
                })
            eligible = [choice for choice in choices if choice["trades"] >= 20 and choice["lower80"] > 0]
            mapping[state] = max(eligible, key=lambda choice: choice["mean_log"]) if eligible else None
            intensities = [float(event["g023_intensity"]) for event in group]
            thresholds[state] = float(np.quantile(intensities, 0.90)) if len(intensities) >= 5 else np.inf
        test_events = [event for event in events if start <= event["entry_bar"] < stop]
        for event in test_events:
            policy = mapping[event["cash_state"]]
            if policy is None or event["entry_bar"] + policy["holding_bars"] >= bars:
                continue
            schedule.append({
                **event, "window_id": window_id, "holding_bars": policy["holding_bars"],
                "aggressive": bool(event["g023_intensity"] >= thresholds[event["cash_state"]]),
            })
        windows.append({
            "window_id": window_id, "start_bar": start, "stop_bar": stop,
            "start_ms": int(panel["grid_ms"][start]), "stop_ms": int(panel["grid_ms"][stop - 1]),
            "training_events": len(training), "test_events": len(test_events),
            "selected_events": sum(item["window_id"] == window_id for item in schedule),
            "mapping": mapping,
        })
    return schedule, windows


__all__ = ["PRODUCTS", "STALE_BARS", "add_cash_states", "learn_cash_schedule", "load_coinbase_panel"]
