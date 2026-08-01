"""Independent causal replay of the twelve frozen B33 candidates."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .core import CostModel, ExecutionConfig, FillResult
from .data import SPLIT_END_MS
from .metrics import trade_metrics


REFERENCE_CAPITAL = 100_000.0
REFERENCE_NOTIONAL = 10_000.0
DAY_MS = 86_400_000
DEVELOPMENT_START_MS = 1_638_316_800_000
SELECTION_START_MS = 1_704_067_200_000


@dataclass
class OpenTrade:
    symbol: str
    entry_index: int
    entry_time_ms: int
    quantity: float
    entry: FillResult
    stop_price: float
    funding: float = 0.0
    funding_events: int = 0


@dataclass
class ReplayAccumulator:
    trades: list[dict[str, object]] = field(default_factory=list)
    requested_entries: int = 0
    rejected_entries: int = 0
    partial_entries: int = 0
    capacity_breaches: int = 0


def _scenario(config: dict[str, Any], name: str) -> ExecutionConfig:
    values = config["execution"][name]
    return ExecutionConfig(
        fee_bps=float(values["taker_fee_bps_per_side"]),
        half_spread_bps=float(values["half_spread_bps"]),
        slippage_bps=float(values["slippage_bps_per_side"]),
        impact_coefficient=1.0,
        participation_cap=0.02,
        latency_bars=int(values["latency_bars"]),
    )


def _rolling_sum(values: np.ndarray, window: int) -> np.ndarray:
    result = np.full(values.size, np.nan, dtype=np.float64)
    cumulative = np.concatenate(([0.0], np.cumsum(values, dtype=np.float64)))
    result[window - 1 :] = cumulative[window:] - cumulative[:-window]
    return result


def _features(panel: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    grid = panel["grid_ms"]
    funding_bar = np.zeros(grid.size, dtype=np.float64)
    indexes = np.searchsorted(grid, panel["funding_time_ms"])
    valid = (indexes >= 0) & (indexes < grid.size)
    valid_indexes = np.flatnonzero(valid)
    valid[valid_indexes] &= (
        grid[indexes[valid_indexes]] == panel["funding_time_ms"][valid_indexes]
    )
    np.add.at(funding_bar, indexes[valid], panel["funding_rate"][valid])
    funding_sum = _rolling_sum(funding_bar, 864)

    close = panel["close"].astype(np.float64, copy=False)
    log_return = np.full(close.size, np.nan, dtype=np.float64)
    valid_price = (close[1:] > 0) & (close[:-1] > 0)
    log_return[1:][valid_price] = np.log(close[1:][valid_price] / close[:-1][valid_price])
    rv = (
        pd.Series(log_return)
        .rolling(3456, min_periods=3111)
        .std(ddof=0)
        .to_numpy(dtype=np.float64)
    )
    lookback = 144
    ret = np.full(close.size, np.nan, dtype=np.float64)
    valid_ret = (close[lookback:] > 0) & (close[:-lookback] > 0)
    ret[lookback:][valid_ret] = np.log(
        close[lookback:][valid_ret] / close[:-lookback][valid_ret]
    )
    norm = ret / (rv * np.sqrt(lookback))
    oi = panel["open_interest"].astype(np.float64, copy=False)
    oi_lag = np.concatenate(([np.nan], oi[:-1]))
    d_oi = np.full(close.size, np.nan, dtype=np.float64)
    base = oi_lag[:-lookback]
    current = oi_lag[lookback:]
    valid_oi = np.isfinite(base) & np.isfinite(current) & (base > 0)
    d_oi[lookback:][valid_oi] = current[valid_oi] / base[valid_oi] - 1.0
    new_longs = (ret > 0) & (d_oi > 0) & np.isfinite(norm)
    new_shorts = (ret < 0) & (d_oi > 0) & np.isfinite(norm)
    return {
        "funding_bar": funding_bar,
        "funding_sum_3d": funding_sum,
        "ret_norm_12h": norm,
        "d_oi_12h": d_oi,
        "new_longs": new_longs,
        "new_shorts": new_shorts,
    }


def _exit_trade(
    *,
    opened: OpenTrade,
    exit_fill: FillResult,
    exit_index: int,
    exit_time_ms: int,
    reason: str,
    accumulator: ReplayAccumulator,
    daily_pnl: dict[str, float] | None = None,
) -> None:
    price_pnl = opened.quantity * (exit_fill.price - opened.entry.price)
    net = price_pnl - opened.entry.fee - exit_fill.fee + opened.funding
    costs = (
        opened.entry.fee
        + exit_fill.fee
        + opened.entry.spread_cost
        + exit_fill.spread_cost
        + opened.entry.slippage_cost
        + exit_fill.slippage_cost
        + opened.entry.impact_cost
        + exit_fill.impact_cost
    )
    row: dict[str, object] = {
            "symbol": opened.symbol,
            "entry_time_ms": opened.entry_time_ms,
            "exit_time_ms": exit_time_ms,
            "entry_index": opened.entry_index,
            "exit_index": exit_index,
            "quantity": opened.quantity,
            "entry_price": opened.entry.price,
            "exit_price": exit_fill.price,
            "funding_pnl": opened.funding,
            "funding_events": opened.funding_events,
            "fees": opened.entry.fee + exit_fill.fee,
            "execution_cost_attribution": costs,
            "net_pnl": net,
            "exit_reason": reason,
            "entry_participation": opened.entry.participation,
            "exit_participation": exit_fill.participation,
        }
    if daily_pnl is not None:
        if abs(sum(daily_pnl.values()) - net) > 1e-6:
            raise AssertionError("daily mark-to-market does not reconcile to campaign PnL")
        row["daily_pnl"] = daily_pnl
    accumulator.trades.append(row)


def simulate_symbol(
    *,
    symbol: str,
    panel: dict[str, np.ndarray],
    features: dict[str, np.ndarray],
    candidate: dict[str, Any],
    execution: ExecutionConfig,
    split_start_ms: int,
    split_end_ms: int,
    accumulator: ReplayAccumulator,
) -> None:
    model = CostModel(execution)
    params = candidate["parameters"]
    grid = panel["grid_ms"]
    start = int(np.searchsorted(grid, split_start_ms))
    end = int(np.searchsorted(grid, split_end_ms))

    def known_volume(index: int) -> float | None:
        if index <= 0:
            return None
        value = float(panel["quote_volume"][index - 1])
        return value if np.isfinite(value) and value > 0 else None

    # Precompute sparse decision events.  This is economically identical to a
    # bar loop but avoids revisiting ~2.2 million no-op bars per candidate.
    tradable = (
        np.isfinite(panel["open"])
        & np.isfinite(panel["close"])
        & np.isfinite(panel["quote_volume"])
        & (panel["open"] > 0)
        & (panel["close"] > 0)
        & (panel["quote_volume"] > 0)
    )
    if candidate["family"] == "C_FUNDING_CROWDING":
        threshold = float(params["trigger_threshold"])
        funding_sum = features["funding_sum_3d"]
        entry_mask = tradable & np.isfinite(funding_sum) & (funding_sum <= -threshold)
        inactive_mask = ~np.isfinite(funding_sum) | (funding_sum > -0.5 * threshold)
    else:
        norm = features["ret_norm_12h"]
        d_oi = features["d_oi_12h"]
        entry_mask = (
            tradable
            & features["new_longs"]
            & (np.abs(norm) >= float(params["move_threshold_sigma"]))
            & (np.abs(d_oi) >= float(params["d_oi_threshold"]))
        )
        inactive_mask = features["new_shorts"]
    entry_decisions = np.flatnonzero(entry_mask[start:end]) + start
    inactive_decisions = np.flatnonzero(inactive_mask[start:end]) + start

    # Funding cashflow per unit uses the prior completed mark.  Prefix sums
    # make exact event accounting independent of the number of quiet bars.
    funding_rate = features["funding_bar"]
    prior_mark = np.concatenate(([np.nan], panel["mark"][:-1])).astype(np.float64)
    prior_close = np.concatenate(([np.nan], panel["close"][:-1])).astype(np.float64)
    marks = np.where(np.isfinite(prior_mark) & (prior_mark > 0), prior_mark, prior_close)
    funding_per_unit = np.where(funding_rate != 0.0, -marks * funding_rate, 0.0)
    funding_per_unit[~np.isfinite(funding_per_unit)] = 0.0
    funding_prefix = np.concatenate(([0.0], np.cumsum(funding_per_unit)))
    funding_event_prefix = np.concatenate(([0], np.cumsum(funding_rate != 0.0)))

    def valid_close_before(exclusive_index: int) -> float:
        closes = panel["close"][:exclusive_index]
        valid = np.flatnonzero(np.isfinite(closes) & (closes > 0))
        if not valid.size:
            raise RuntimeError(f"no causal mark before index {exclusive_index} for {symbol}")
        return float(closes[int(valid[-1])])

    def daily_mark_to_market(
        opened: OpenTrade, exit_fill: FillResult, exit_index: int
    ) -> dict[str, float]:
        entry_day = opened.entry_time_ms // DAY_MS
        exit_day = int(grid[exit_index]) // DAY_MS
        daily: dict[str, float] = {}
        for day_number in range(entry_day, exit_day + 1):
            day_start_ms = day_number * DAY_MS
            next_day_ms = day_start_ms + DAY_MS
            if day_number == entry_day:
                start_price = opened.entry.price
            else:
                start_index = int(np.searchsorted(grid, day_start_ms))
                start_price = valid_close_before(start_index)
            if day_number == exit_day:
                end_price = exit_fill.price
            else:
                next_index = int(np.searchsorted(grid, next_day_ms))
                end_price = valid_close_before(next_index)
            pnl = opened.quantity * (end_price - start_price)
            if day_number == entry_day:
                pnl -= opened.entry.fee
            if day_number == exit_day:
                pnl -= exit_fill.fee
            event_indexes = np.arange(opened.entry_index + 1, exit_index + 1)
            if event_indexes.size:
                event_days = grid[event_indexes] // DAY_MS
                pnl += opened.quantity * float(
                    funding_per_unit[event_indexes][event_days == day_number].sum()
                )
            day_key = np.datetime_as_string(
                np.datetime64(day_start_ms, "ms"), unit="D"
            )
            daily[str(day_key)] = float(pnl)
        return daily

    cursor = start
    entry_pointer = 0
    while True:
        entry_pointer = int(np.searchsorted(entry_decisions, cursor, side="left"))
        if entry_pointer >= entry_decisions.size:
            break
        decision_index = int(entry_decisions[entry_pointer])
        entry_index = decision_index + execution.latency_bars
        if entry_index >= end - 1:
            break
        open_price = float(panel["open"][entry_index])
        if not np.isfinite(open_price) or open_price <= 0:
            cursor = decision_index + 1
            continue

        accumulator.requested_entries += 1
        requested_quantity = REFERENCE_NOTIONAL / open_price
        entry_fill = model.taker_fill(
            side=1,
            requested_quantity=requested_quantity,
            reference_price=open_price,
            known_quote_volume=known_volume(entry_index),
            enforce_capacity=True,
        )
        if entry_fill is None:
            accumulator.rejected_entries += 1
            cursor = decision_index + 1
            continue
        if abs(entry_fill.signed_quantity) + 1e-12 < requested_quantity:
            accumulator.partial_entries += 1
        opened = OpenTrade(
            symbol=symbol,
            entry_index=entry_index,
            entry_time_ms=int(grid[entry_index]),
            quantity=abs(entry_fill.signed_quantity),
            entry=entry_fill,
            stop_price=entry_fill.price * (1.0 - float(params["catastrophic_stop_fraction"])),
        )

        max_hold_decision = entry_index + int(params["max_hold_bars"]) - 1
        inactive_pointer = int(np.searchsorted(inactive_decisions, entry_index, side="left"))
        inactive_decision = (
            int(inactive_decisions[inactive_pointer])
            if inactive_pointer < inactive_decisions.size
            else end
        )
        if inactive_decision <= max_hold_decision:
            exit_decision = inactive_decision
            exit_reason = "STATE_INACTIVE"
        else:
            exit_decision = max_hold_decision
            exit_reason = "MAX_HOLD"
        planned_exit = exit_decision + execution.latency_bars
        if planned_exit >= end:
            planned_exit = end - 1
            exit_reason = "SPLIT_END"

        # Stop is evaluated only on bars whose intrabar path occurs before the
        # scheduled exit open.  A gap uses the first executable open.
        lows = panel["low"][entry_index:planned_exit]
        stop_hits = np.flatnonzero(np.isfinite(lows) & (lows <= opened.stop_price))
        if stop_hits.size:
            exit_index = entry_index + int(stop_hits[0])
            exit_reference = min(float(panel["open"][exit_index]), opened.stop_price)
            exit_reason = "STOP"
        else:
            exit_index = planned_exit
            exit_reference = float(panel["open"][exit_index])
        if not np.isfinite(exit_reference) or exit_reference <= 0:
            # A scheduled close cannot be silently dropped.  Walk backward to
            # the latest valid in-split open and label it forced.
            valid_exits = np.flatnonzero(
                np.isfinite(panel["open"][entry_index : exit_index + 1])
                & (panel["open"][entry_index : exit_index + 1] > 0)
            )
            if not valid_exits.size:
                raise RuntimeError(f"no executable exit for {symbol}")
            exit_index = entry_index + int(valid_exits[-1])
            exit_reference = float(panel["open"][exit_index])
            exit_reason = "SPLIT_END"

        # Entry funding at the same timestamp precedes the entry and is
        # excluded; exit funding precedes exit and is included.
        opened.funding = opened.quantity * float(
            funding_prefix[exit_index + 1] - funding_prefix[entry_index + 1]
        )
        opened.funding_events = int(
            funding_event_prefix[exit_index + 1] - funding_event_prefix[entry_index + 1]
        )
        qv = known_volume(exit_index)
        participation = opened.quantity * exit_reference / qv if qv else 0.0
        if participation > execution.participation_cap:
            accumulator.capacity_breaches += 1
        exit_fill = model.taker_fill(
            side=-1,
            requested_quantity=opened.quantity,
            reference_price=exit_reference,
            known_quote_volume=qv,
            enforce_capacity=False,
        )
        assert exit_fill is not None
        _exit_trade(
            opened=opened,
            exit_fill=exit_fill,
            exit_index=exit_index,
            exit_time_ms=int(grid[exit_index]),
            reason=exit_reason,
            accumulator=accumulator,
            daily_pnl=daily_mark_to_market(opened, exit_fill, exit_index),
        )
        cursor = exit_index


def run_replay(
    *,
    cache_root: Path,
    split: str,
    scenarios: list[str],
    recoverability_path: Path,
    config_path: Path,
) -> dict[str, object]:
    split = split.upper()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    recoverability = json.loads(recoverability_path.read_text(encoding="utf-8"))
    candidates = recoverability["candidates"]
    split_start = DEVELOPMENT_START_MS if split == "DEVELOPMENT" else SELECTION_START_MS
    split_end = SPLIT_END_MS[split]
    scenario_results: dict[str, object] = {}
    for scenario_name in scenarios:
        execution = _scenario(config, scenario_name)
        accumulators = {row["candidate_id"]: ReplayAccumulator() for row in candidates}
        for path in sorted((cache_root / split.lower()).glob("*.npz")):
            with np.load(path, allow_pickle=False) as source:
                panel = {key: source[key] for key in source.files}
            features = _features(panel)
            for candidate in candidates:
                simulate_symbol(
                    symbol=path.stem,
                    panel=panel,
                    features=features,
                    candidate=candidate,
                    execution=execution,
                    split_start_ms=split_start,
                    split_end_ms=split_end,
                    accumulator=accumulators[candidate["candidate_id"]],
                )
        midpoint = split_start + (split_end - split_start) // 2
        rows = []
        for candidate in candidates:
            acc = accumulators[candidate["candidate_id"]]
            metrics = trade_metrics(
                acc.trades,
                capital=REFERENCE_CAPITAL,
                split_midpoint_ms=midpoint,
                include_bootstrap=split == "SELECTION" and scenario_name in {"adverse", "perturbed"},
            )
            rows.append(
                {
                    "candidate_id": candidate["candidate_id"],
                    "candidate_sha256": candidate["candidate_sha256"],
                    "family": candidate["family"],
                    "metrics": metrics,
                    "execution": {
                        "requested_entries": acc.requested_entries,
                        "rejected_entries": acc.rejected_entries,
                        "partial_entries": acc.partial_entries,
                        "capacity_breaches": acc.capacity_breaches,
                    },
                    "trades": acc.trades,
                }
            )
        scenario_results[scenario_name.upper()] = rows
    return {
        "schema_version": "1.0",
        "engine": "independent_causal_b33_v1",
        "split": split,
        "split_start_ms": split_start,
        "split_end_ms": split_end,
        "confirmation_opened": False,
        "candidate_count": len(candidates),
        "scenarios": scenario_results,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=("DEVELOPMENT", "SELECTION"))
    parser.add_argument("--cache-root", type=Path, default=Path("data/derived/b33"))
    parser.add_argument("--scenarios", nargs="+", default=["base", "adverse"])
    parser.add_argument(
        "--recoverability", type=Path, default=Path("artifacts/preflight/b33_recoverability.json")
    )
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--include-trades", action="store_true")
    args = parser.parse_args()
    result = run_replay(
        cache_root=args.cache_root,
        split=args.split,
        scenarios=args.scenarios,
        recoverability_path=args.recoverability,
        config_path=args.config,
    )
    if not args.include_trades:
        for rows in result["scenarios"].values():
            for row in rows:
                row.pop("trades", None)
    encoded = json.dumps(result, indent=2, sort_keys=True, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)


if __name__ == "__main__":
    main()
