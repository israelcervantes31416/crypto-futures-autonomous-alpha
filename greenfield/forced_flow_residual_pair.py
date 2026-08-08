"""Frozen G024 beta-residual event states and two-leg pair ledger."""

from __future__ import annotations

from typing import Iterable

import numpy as np

from greenfield.coinm_forced_flow import Config, _bootstrap_lower_mean_log


HOUR_BARS = 12
BETA_HOURS = 30 * 24
BETA_MINIMUM = int(BETA_HOURS * 0.70)


def add_residual_states(events: list[dict], panel: dict[str, np.ndarray]) -> tuple[list[dict], dict[str, int]]:
    open_, close = np.asarray(panel["open"], float), np.asarray(panel["close"], float)
    symbols = [str(value) for value in panel["symbols"]]
    btc = symbols.index("BTCUSDT")
    accepted = []
    diagnostic = {
        "inherited_events": len(events), "btc_signal_flat": 0, "beta_unavailable": 0,
        "residual_wrong_direction": 0, "residual_absorb_events": 0, "residual_flow_events": 0,
    }
    for original in events:
        event = dict(original)
        symbol, t = int(event["symbol"]), int(event["bar"])
        if symbol == btc:
            diagnostic["btc_signal_flat"] += 1
            continue
        ends = t - 1 - np.arange(BETA_HOURS) * HOUR_BARS
        starts = ends - HOUR_BARS
        valid_indices = starts >= 0
        ends, starts = ends[valid_indices], starts[valid_indices]
        if len(ends) < BETA_MINIMUM:
            diagnostic["beta_unavailable"] += 1
            continue
        with np.errstate(divide="ignore", invalid="ignore"):
            alt_returns = np.log(close[ends, symbol] / close[starts, symbol])
            btc_returns = np.log(close[ends, btc] / close[starts, btc])
        finite = np.isfinite(alt_returns) & np.isfinite(btc_returns)
        if finite.sum() < BETA_MINIMUM or np.var(btc_returns[finite]) <= 0:
            diagnostic["beta_unavailable"] += 1
            continue
        beta_raw = float(np.cov(alt_returns[finite], btc_returns[finite], ddof=0)[0, 1] / np.var(btc_returns[finite]))
        beta = float(np.clip(beta_raw, 0.25, 2.5))
        impulse_values = (open_[t - 11, symbol], close[t, symbol], open_[t - 11, btc], close[t, btc])
        if t < 11 or not np.isfinite(impulse_values).all() or min(impulse_values[0], impulse_values[2]) <= 0:
            diagnostic["beta_unavailable"] += 1
            continue
        alt_impulse = float(np.log(impulse_values[1] / impulse_values[0]))
        btc_impulse = float(np.log(impulse_values[3] / impulse_values[2]))
        residual = alt_impulse - beta * btc_impulse
        direction = int(event["forced_direction"])
        if direction * residual <= 0:
            diagnostic["residual_wrong_direction"] += 1
            continue
        if bool(event["absorption"]):
            state, action = "RESIDUAL_ABSORB", "FADE"
        else:
            state, action = "RESIDUAL_FLOW", "FOLLOW"
        diagnostic[f"{state.lower()}_events"] += 1
        alt_side = direction * (1 if action == "FOLLOW" else -1)
        accepted.append({
            **event, "residual_state": state, "action": action,
            "side": alt_side, "btc_side": -alt_side, "btc_symbol": btc,
            "beta_raw": beta_raw, "beta": beta, "event_residual": residual,
            "alt_weight": 1 / (1 + beta), "btc_weight": beta / (1 + beta),
            "g024_intensity": float(event["intensity"] * abs(residual)),
        })
    return accepted, diagnostic


def _leg_return(entry: int, symbol: int, side: int, holding: int,
                panel: dict[str, np.ndarray], cost: float, config: Config) -> float | None:
    open_, high, low = (np.asarray(panel[name], float) for name in ("open", "high", "low"))
    funding = np.asarray(panel["funding"], float)
    exit_bar = entry + holding
    if exit_bar >= len(open_) or not np.isfinite(open_[entry, symbol]) or open_[entry, symbol] <= 0:
        return None
    entry_price = float(open_[entry, symbol])
    stop = entry_price * (1 - config.stop_fraction if side > 0 else 1 + config.stop_fraction)
    exit_price = float(open_[exit_bar, symbol]) if np.isfinite(open_[exit_bar, symbol]) else np.nan
    resolved = exit_bar
    for bar in range(entry, exit_bar):
        if not np.isfinite((open_[bar, symbol], high[bar, symbol], low[bar, symbol])).all():
            return -1.0
        if side > 0 and low[bar, symbol] <= stop:
            exit_price, resolved = min(stop, float(open_[bar, symbol])), bar
            break
        if side < 0 and high[bar, symbol] >= stop:
            exit_price, resolved = max(stop, float(open_[bar, symbol])), bar
            break
    if not np.isfinite(exit_price) or exit_price <= 0:
        return -1.0
    funding_cost = side * float(np.nansum(funding[entry:resolved + 1, symbol]))
    return float(side * (exit_price / entry_price - 1) - cost - funding_cost)


def pair_return(event: dict, holding: int, panel: dict[str, np.ndarray],
                cost: float, config: Config, unhedged: bool = False) -> float:
    entry, symbol = int(event["entry_bar"]), int(event["symbol"])
    alt = _leg_return(entry, symbol, int(event["side"]), holding, panel, cost, config)
    if unhedged:
        return 0.0 if alt is None else alt
    btc = _leg_return(entry, int(event["btc_symbol"]), int(event["btc_side"]), holding, panel, cost, config)
    if alt is None or btc is None:
        return 0.0
    return float(event["alt_weight"] * alt + event["btc_weight"] * btc)


def _nonoverlap_pair_returns(events: Iterable[dict], holding: int, panel: dict[str, np.ndarray],
                             cost: float, config: Config, resolved_before: int) -> np.ndarray:
    out = []
    last_exit: dict[int, int] = {}
    for event in sorted(events, key=lambda item: (item["entry_bar"], item["symbol"])):
        symbol, entry = int(event["symbol"]), int(event["entry_bar"])
        if entry <= last_exit.get(symbol, -1) or entry + holding >= resolved_before:
            continue
        out.append(pair_return(event, holding, panel, cost, config))
        last_exit[symbol] = entry + holding
    return np.asarray(out, float)


def learn_pair_schedule(events: list[dict], panel: dict[str, np.ndarray],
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
        for state in ("RESIDUAL_ABSORB", "RESIDUAL_FLOW"):
            group = [event for event in training if event["residual_state"] == state]
            choices = []
            for holding in config.holding_bars:
                returns = _nonoverlap_pair_returns(group, holding, panel, config.cost_round_trip, config, train_stop)
                lower = _bootstrap_lower_mean_log(
                    returns, config.seed + 90_000 + window_id * 101 + holding,
                )
                mean_log = float(np.mean(np.log(np.maximum(1 + returns, 1e-12)))) if len(returns) else -np.inf
                choices.append({
                    "holding_bars": holding, "trades": len(returns),
                    "mean_log": mean_log, "lower80": lower,
                })
            eligible = [choice for choice in choices if choice["trades"] >= 20 and choice["lower80"] > 0]
            mapping[state] = max(eligible, key=lambda choice: choice["mean_log"]) if eligible else None
            intensities = [float(event["g024_intensity"]) for event in group]
            thresholds[state] = float(np.quantile(intensities, 0.90)) if len(intensities) >= 5 else np.inf
        test_events = [event for event in events if start <= event["entry_bar"] < stop]
        for event in test_events:
            policy = mapping[event["residual_state"]]
            if policy is None or event["entry_bar"] + policy["holding_bars"] >= bars:
                continue
            schedule.append({
                **event, "window_id": window_id, "holding_bars": policy["holding_bars"],
                "aggressive": bool(event["g024_intensity"] >= thresholds[event["residual_state"]]),
            })
        windows.append({
            "window_id": window_id, "start_bar": start, "stop_bar": stop,
            "start_ms": int(panel["grid_ms"][start]), "stop_ms": int(panel["grid_ms"][stop - 1]),
            "training_events": len(training), "test_events": len(test_events),
            "selected_events": sum(item["window_id"] == window_id for item in schedule),
            "mapping": mapping,
        })
    return schedule, windows


def replay_pairs(schedule: list[dict], panel: dict[str, np.ndarray], config: Config,
                 round_trip_cost: float, delay_bars: int = 0, invert: bool = False,
                 unhedged: bool = False) -> dict[str, object]:
    grid = np.asarray(panel["grid_ms"], np.int64)
    open_, high, low, close = (np.asarray(panel[name], float) for name in ("open", "high", "low", "close"))
    funding = np.asarray(panel["funding"], float)
    candidates = []
    for original in schedule:
        event = dict(original)
        event["entry_bar"] += delay_bars
        if invert:
            event["side"] *= -1
            event["btc_side"] *= -1
        if event["entry_bar"] + event["holding_bars"] < len(grid):
            candidates.append(event)
    by_entry: dict[int, list[dict]] = {}
    for event in sorted(candidates, key=lambda item: (item["entry_bar"], item["symbol"])):
        by_entry.setdefault(int(event["entry_bar"]), []).append(event)

    equity = 1.0
    curve = np.ones(len(grid), float)
    active: list[dict] = []
    trades, leg_trades = [], []
    missed = 0
    one_way = round_trip_cost / 2
    first_signal = min(by_entry, default=len(grid) - 1)

    def finish(pair: dict, reason: str) -> None:
        pair["exit_reason"] = reason
        pair["net_return"] = pair["pnl"] / pair["requested_notional"]
        pair["equity_return"] = pair["pnl"] / pair["start_equity"]
        pair["executed_legs"] = len(pair["leg_records"])
        trades.append(pair)

    for bar in range(first_signal, len(grid)):
        remaining_pairs = []
        for pair in active:
            if bar >= pair["exit_bar"]:
                for position in pair["positions"]:
                    symbol, side = position["symbol"], position["side"]
                    px = open_[bar, symbol]
                    if not np.isfinite(px) or px <= 0:
                        pnl, reason = -position["notional"], "MISSING"
                    else:
                        pnl = side * position["quantity"] * (px - position["mark"]) - one_way * position["notional"]
                        reason = "TIME"
                    equity += pnl
                    pair["pnl"] += pnl
                    position["pnl"] += pnl
                    position["exit_reason"] = reason
                    position["net_return"] = position["pnl"] / position["notional"]
                    pair["leg_records"].append(position)
                    leg_trades.append(position)
                finish(pair, "TIME")
            else:
                remaining_pairs.append(pair)
        active = remaining_pairs

        for event in by_entry.get(bar, []):
            if len(active) >= 4 or any(pair["symbol"] == event["symbol"] for pair in active):
                missed += 1
                continue
            requested = config.slice_fraction * equity
            reserved = sum(pair["requested_notional"] for pair in active)
            if requested <= 0 or reserved + requested > config.max_gross * equity + 1e-12:
                missed += 1
                continue
            leg_specs = [(int(event["symbol"]), int(event["side"]), 1.0 if unhedged else float(event["alt_weight"]))]
            if not unhedged:
                leg_specs.append((int(event["btc_symbol"]), int(event["btc_side"]), float(event["btc_weight"])))
            if any(not np.isfinite(open_[bar, symbol]) or open_[bar, symbol] <= 0 for symbol, _, _ in leg_specs):
                missed += 1
                continue
            start_equity = equity
            positions = []
            pnl = 0.0
            for symbol, side, weight in leg_specs:
                notional = requested * weight
                px = float(open_[bar, symbol])
                entry_cost = one_way * notional
                equity -= entry_cost
                pnl -= entry_cost
                positions.append({
                    "symbol": symbol, "side": side, "notional": notional,
                    "quantity": notional / px, "entry_price": px, "mark": px,
                    "pnl": -entry_cost,
                    "stop_price": px * (1 - config.stop_fraction if side > 0 else 1 + config.stop_fraction),
                })
            active.append({
                **event, "start_equity": start_equity, "requested_notional": requested,
                "exit_bar": bar + int(event["holding_bars"]), "positions": positions,
                "leg_records": [], "pnl": pnl,
            })

        for pair in active:
            remaining_positions = []
            for position in pair["positions"]:
                symbol, side = position["symbol"], position["side"]
                values = (open_[bar, symbol], high[bar, symbol], low[bar, symbol], close[bar, symbol])
                if not np.isfinite(values).all():
                    pnl = -position["notional"]
                    equity += pnl
                    pair["pnl"] += pnl
                    position["pnl"] += pnl
                    position["exit_reason"] = "MISSING"
                    position["net_return"] = position["pnl"] / position["notional"]
                    pair["leg_records"].append(position)
                    leg_trades.append(position)
                    continue
                stopped = (side > 0 and low[bar, symbol] <= position["stop_price"]) or (
                    side < 0 and high[bar, symbol] >= position["stop_price"]
                )
                if stopped:
                    fill = min(position["stop_price"], open_[bar, symbol]) if side > 0 else max(position["stop_price"], open_[bar, symbol])
                    pnl = side * position["quantity"] * (fill - position["mark"]) - one_way * position["notional"]
                    equity += pnl
                    pair["pnl"] += pnl
                    position["pnl"] += pnl
                    position["exit_reason"] = "CATASTROPHIC_STOP"
                    position["net_return"] = position["pnl"] / position["notional"]
                    pair["leg_records"].append(position)
                    leg_trades.append(position)
                    continue
                pnl = side * position["quantity"] * (close[bar, symbol] - position["mark"])
                funding_pnl = -side * position["notional"] * funding[bar, symbol]
                equity += pnl + funding_pnl
                pair["pnl"] += pnl + funding_pnl
                position["pnl"] += pnl + funding_pnl
                position["mark"] = float(close[bar, symbol])
                remaining_positions.append(position)
            pair["positions"] = remaining_positions
        curve[bar] = equity
        if equity <= 0:
            curve[bar:] = equity
            break

    if active:
        bar = len(grid) - 1
        for pair in active:
            for position in pair["positions"]:
                symbol, side = position["symbol"], position["side"]
                px = close[bar, symbol]
                pnl = -position["notional"] if not np.isfinite(px) else (
                    side * position["quantity"] * (px - position["mark"]) - one_way * position["notional"]
                )
                equity += pnl
                pair["pnl"] += pnl
                position["pnl"] += pnl
                position["exit_reason"] = "END_OF_DATA"
                position["net_return"] = position["pnl"] / position["notional"]
                pair["leg_records"].append(position)
                leg_trades.append(position)
            finish(pair, "END_OF_DATA")
        curve[-1] = equity
    return {
        "equity_5m": curve, "trades": trades, "leg_trades": leg_trades,
        "missed_signals": missed, "first_signal_bar": first_signal,
    }


__all__ = ["add_residual_states", "learn_pair_schedule", "pair_return", "replay_pairs"]
