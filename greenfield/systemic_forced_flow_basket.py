"""Frozen G022 systemic forced-flow cluster and basket mechanics."""

from __future__ import annotations

from hashlib import sha256
from typing import Iterable

import numpy as np

from greenfield.coinm_forced_flow import Config, _bootstrap_lower_mean_log, event_return


CLUSTER_BARS = 12
ENTRY_LAG_BARS = 14


def cluster_events(events: Iterable[dict], bars: int) -> list[dict]:
    """Build non-chaining, direction-specific 60-minute clusters causally."""
    clusters: list[dict] = []
    cluster_id = 0
    for direction in (-1, 1):
        ordered = sorted(
            (dict(event) for event in events if int(event["forced_direction"]) == direction),
            key=lambda event: (int(event["bar"]), int(event["symbol"])),
        )
        cursor = 0
        while cursor < len(ordered):
            anchor = int(ordered[cursor]["bar"])
            stop = anchor + CLUSTER_BARS
            end = cursor
            while end < len(ordered) and int(ordered[end]["bar"]) <= stop:
                end += 1
            members = ordered[cursor:end]
            by_symbol: dict[int, dict] = {}
            for member in members:
                symbol = int(member["symbol"])
                by_symbol.setdefault(symbol, member)
            members = [by_symbol[symbol] for symbol in sorted(by_symbol)]
            entry = anchor + ENTRY_LAG_BARS
            if len(members) >= 2 and entry < bars:
                absorbed = float(np.mean([bool(member["absorption"]) for member in members]))
                clusters.append({
                    "cluster_id": cluster_id,
                    "anchor_bar": anchor,
                    "entry_bar": entry,
                    "forced_direction": direction,
                    "morphology": "SYSTEMIC_ABSORB" if absorbed >= 0.5 else "SYSTEMIC_FLOW",
                    "absorption_fraction": absorbed,
                    "intensity": float(sum(np.log1p(max(0.0, float(member["intensity"]))) for member in members)),
                    "member_count": len(members),
                    "members": members,
                })
                cluster_id += 1
            cursor = end
    return sorted(clusters, key=lambda item: (item["entry_bar"], item["anchor_bar"], item["forced_direction"]))


def cluster_basket_return(cluster: dict, action: str, holding_bars: int,
                          panel: dict[str, np.ndarray], cost: float, config: Config) -> float:
    """Return on the full reserved gross; a missing entry leg remains cash."""
    open_ = np.asarray(panel["open"], float)
    entry = int(cluster["entry_bar"])
    member_returns = []
    for member in cluster["members"]:
        symbol = int(member["symbol"])
        if entry >= len(open_) or not np.isfinite(open_[entry, symbol]) or open_[entry, symbol] <= 0:
            member_returns.append(0.0)
            continue
        proxy = {
            "symbol": symbol,
            "entry_bar": entry,
            "forced_direction": int(cluster["forced_direction"]),
        }
        member_returns.append(event_return(proxy, action, holding_bars, panel, cost, config))
    return float(np.mean(member_returns)) if member_returns else 0.0


def _nonoverlap_cluster_returns(clusters: Iterable[dict], action: str, holding: int,
                                panel: dict[str, np.ndarray], cost: float, config: Config,
                                resolved_before: int) -> np.ndarray:
    out = []
    last_exit = -1
    for cluster in sorted(clusters, key=lambda item: (item["entry_bar"], item["anchor_bar"], item["forced_direction"])):
        entry = int(cluster["entry_bar"])
        if entry <= last_exit or entry + holding >= resolved_before:
            continue
        out.append(cluster_basket_return(cluster, action, holding, panel, cost, config))
        last_exit = entry + holding
    return np.asarray(out, float)


def learn_cluster_schedule(forced_clusters: list[dict], price_clusters: list[dict],
                           panel: dict[str, np.ndarray], config: Config) -> tuple[list[dict], list[dict], list[dict]]:
    bars = len(panel["grid_ms"])
    first_test = config.minimum_training_bars + config.purge_bars
    schedule: list[dict] = []
    price_schedule: list[dict] = []
    windows = []
    for window_id, start in enumerate(range(first_test, bars, config.test_bars)):
        stop = min(start + config.test_bars, bars)
        train_stop = start - config.purge_bars
        training = [cluster for cluster in forced_clusters if cluster["entry_bar"] < train_stop]
        mapping = {}
        for morphology in ("SYSTEMIC_ABSORB", "SYSTEMIC_FLOW"):
            group = [cluster for cluster in training if cluster["morphology"] == morphology]
            choices = []
            for action in ("FOLLOW", "FADE"):
                for holding in config.holding_bars:
                    returns = _nonoverlap_cluster_returns(
                        group, action, holding, panel, config.cost_round_trip, config, train_stop,
                    )
                    lower = _bootstrap_lower_mean_log(
                        returns, config.seed + 50_000 + window_id * 101 + holding + (0 if action == "FOLLOW" else 1),
                    )
                    mean_log = float(np.mean(np.log(np.maximum(1 + returns, 1e-12)))) if len(returns) else -np.inf
                    choices.append({
                        "action": action, "holding_bars": holding, "trades": len(returns),
                        "mean_log": mean_log, "lower80": lower,
                    })
            eligible = [choice for choice in choices if choice["trades"] >= 20 and choice["lower80"] > 0]
            mapping[morphology] = max(eligible, key=lambda item: item["mean_log"]) if eligible else None

        intensity_values = [float(cluster["intensity"]) for cluster in training]
        intensity_threshold = float(np.quantile(intensity_values, 0.90)) if len(intensity_values) >= 5 else np.inf
        test_clusters = [cluster for cluster in forced_clusters if start <= cluster["entry_bar"] < stop]
        for cluster in test_clusters:
            policy = mapping[cluster["morphology"]]
            if policy is None or cluster["entry_bar"] + policy["holding_bars"] >= bars:
                continue
            schedule.append({
                **cluster, "window_id": window_id, "action": policy["action"],
                "holding_bars": policy["holding_bars"],
                "side": cluster["forced_direction"] * (1 if policy["action"] == "FOLLOW" else -1),
                "aggressive": bool(cluster["intensity"] >= intensity_threshold),
            })

        train_price = [cluster for cluster in price_clusters if cluster["entry_bar"] < train_stop]
        forced_rate = min(1.0, len(training) / max(len(train_price), 1))
        for cluster in [item for item in price_clusters if start <= item["entry_bar"] < stop]:
            digest = sha256(
                f"{config.seed}:G022:{cluster['anchor_bar']}:{cluster['forced_direction']}".encode()
            ).digest()
            uniform = int.from_bytes(digest[:8], "big") / 2**64
            policy = mapping[cluster["morphology"]]
            if uniform >= forced_rate or policy is None or cluster["entry_bar"] + policy["holding_bars"] >= bars:
                continue
            price_schedule.append({
                **cluster, "window_id": window_id, "action": policy["action"],
                "holding_bars": policy["holding_bars"],
                "side": cluster["forced_direction"] * (1 if policy["action"] == "FOLLOW" else -1),
                "aggressive": False,
            })
        windows.append({
            "window_id": window_id, "start_bar": start, "stop_bar": stop,
            "start_ms": int(panel["grid_ms"][start]), "stop_ms": int(panel["grid_ms"][stop - 1]),
            "training_clusters": len(training), "test_clusters": len(test_clusters),
            "selected_clusters": sum(item["window_id"] == window_id for item in schedule),
            "price_control_clusters": sum(item["window_id"] == window_id for item in price_schedule),
            "mapping": mapping,
        })
    return schedule, price_schedule, windows


def replay_cluster_baskets(schedule: list[dict], panel: dict[str, np.ndarray], config: Config,
                           round_trip_cost: float, delay_bars: int = 0,
                           invert: bool = False) -> dict[str, object]:
    grid = np.asarray(panel["grid_ms"], np.int64)
    open_, high, low, close = (np.asarray(panel[name], float) for name in ("open", "high", "low", "close"))
    funding = np.asarray(panel["funding"], float)
    candidates = []
    for original in schedule:
        cluster = dict(original)
        cluster["entry_bar"] += delay_bars
        cluster["side"] *= -1 if invert else 1
        if cluster["entry_bar"] + cluster["holding_bars"] < len(grid):
            candidates.append(cluster)
    candidates.sort(key=lambda item: (item["entry_bar"], item["anchor_bar"], item["forced_direction"]))
    by_entry: dict[int, list[dict]] = {}
    for cluster in candidates:
        by_entry.setdefault(int(cluster["entry_bar"]), []).append(cluster)

    equity = 1.0
    curve = np.ones(len(grid), float)
    basket: dict | None = None
    baskets = []
    leg_trades = []
    missed_clusters = 0
    missing_entry_legs = 0
    one_way = round_trip_cost / 2
    first_signal = min(by_entry, default=len(grid) - 1)

    def finish(active: dict, reason: str) -> None:
        active["exit_reason"] = reason
        active["net_return"] = active["pnl"] / active["requested_notional"]
        active["equity_return"] = active["pnl"] / active["start_equity"]
        active["executed_legs"] = len(active["leg_records"])
        active["stopped_legs"] = sum(leg["exit_reason"] == "CATASTROPHIC_STOP" for leg in active["leg_records"])
        baskets.append(active)

    for bar in range(first_signal, len(grid)):
        if basket is not None and bar >= basket["exit_bar"]:
            for position in basket["positions"]:
                symbol, side = position["symbol"], position["side"]
                px = open_[bar, symbol]
                if not np.isfinite(px) or px <= 0:
                    pnl = -position["notional"]
                    reason = "MISSING"
                else:
                    pnl = side * position["quantity"] * (px - position["mark"]) - one_way * position["notional"]
                    reason = "TIME"
                equity += pnl
                basket["pnl"] += pnl
                position["pnl"] += pnl
                position["exit_reason"] = reason
                position["net_return"] = position["pnl"] / position["notional"]
                basket["leg_records"].append(position)
                leg_trades.append(position)
            finish(basket, "TIME")
            basket = None

        arrivals = by_entry.get(bar, [])
        if arrivals:
            if basket is not None:
                missed_clusters += len(arrivals)
            else:
                selected = arrivals[0]
                missed_clusters += len(arrivals) - 1
                start_equity = equity
                requested = config.max_gross * start_equity
                per_leg = requested / selected["member_count"]
                positions = []
                pnl = 0.0
                for member in selected["members"]:
                    symbol = int(member["symbol"])
                    px = open_[bar, symbol]
                    if not np.isfinite(px) or px <= 0:
                        missing_entry_legs += 1
                        continue
                    entry_cost = one_way * per_leg
                    equity -= entry_cost
                    pnl -= entry_cost
                    side = int(selected["side"])
                    positions.append({
                        "cluster_id": selected["cluster_id"], "symbol": symbol, "side": side,
                        "notional": per_leg, "quantity": per_leg / px, "entry_price": float(px),
                        "mark": float(px), "pnl": -entry_cost,
                        "stop_price": float(px * (1 - config.stop_fraction if side > 0 else 1 + config.stop_fraction)),
                    })
                basket = {
                    **{key: value for key, value in selected.items() if key != "members"},
                    "member_symbols": [int(member["symbol"]) for member in selected["members"]],
                    "start_equity": start_equity, "requested_notional": requested,
                    "entry_missing_legs": selected["member_count"] - len(positions),
                    "exit_bar": bar + int(selected["holding_bars"]), "positions": positions,
                    "leg_records": [], "pnl": pnl,
                }

        if basket is not None:
            remaining = []
            for position in basket["positions"]:
                symbol, side = position["symbol"], position["side"]
                values = (open_[bar, symbol], high[bar, symbol], low[bar, symbol], close[bar, symbol])
                if not np.isfinite(values).all():
                    pnl = -position["notional"]
                    equity += pnl
                    basket["pnl"] += pnl
                    position["pnl"] += pnl
                    position["exit_reason"] = "MISSING"
                    position["net_return"] = position["pnl"] / position["notional"]
                    basket["leg_records"].append(position)
                    leg_trades.append(position)
                    continue
                stopped = (side > 0 and low[bar, symbol] <= position["stop_price"]) or (
                    side < 0 and high[bar, symbol] >= position["stop_price"]
                )
                if stopped:
                    fill = min(position["stop_price"], open_[bar, symbol]) if side > 0 else max(position["stop_price"], open_[bar, symbol])
                    pnl = side * position["quantity"] * (fill - position["mark"]) - one_way * position["notional"]
                    equity += pnl
                    basket["pnl"] += pnl
                    position["pnl"] += pnl
                    position["exit_reason"] = "CATASTROPHIC_STOP"
                    position["net_return"] = position["pnl"] / position["notional"]
                    basket["leg_records"].append(position)
                    leg_trades.append(position)
                    continue
                pnl = side * position["quantity"] * (close[bar, symbol] - position["mark"])
                funding_pnl = -side * position["notional"] * funding[bar, symbol]
                equity += pnl + funding_pnl
                basket["pnl"] += pnl + funding_pnl
                position["pnl"] += pnl + funding_pnl
                position["mark"] = float(close[bar, symbol])
                remaining.append(position)
            basket["positions"] = remaining
        curve[bar] = equity
        if equity <= 0:
            curve[bar:] = equity
            break

    if basket is not None:
        bar = len(grid) - 1
        for position in basket["positions"]:
            symbol, side = position["symbol"], position["side"]
            px = close[bar, symbol]
            pnl = -position["notional"] if not np.isfinite(px) else (
                side * position["quantity"] * (px - position["mark"]) - one_way * position["notional"]
            )
            equity += pnl
            basket["pnl"] += pnl
            position["pnl"] += pnl
            position["exit_reason"] = "END_OF_DATA"
            position["net_return"] = position["pnl"] / position["notional"]
            basket["leg_records"].append(position)
            leg_trades.append(position)
        finish(basket, "END_OF_DATA")
        curve[-1] = equity
    return {
        "equity_5m": curve, "trades": baskets, "leg_trades": leg_trades,
        "missed_clusters": missed_clusters, "missing_entry_legs": missing_entry_legs,
        "first_signal_bar": first_signal,
    }
