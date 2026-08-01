"""Small deterministic economic metric helpers."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from math import ceil
from typing import Iterable

import numpy as np


def _period(timestamp_ms: int, kind: str) -> str:
    dt = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)
    if kind == "day":
        return dt.strftime("%Y-%m-%d")
    if kind == "week":
        year, week, _ = dt.isocalendar()
        return f"{year}-W{week:02d}"
    if kind == "month":
        return dt.strftime("%Y-%m")
    if kind == "quarter":
        return f"{dt.year}-Q{(dt.month - 1) // 3 + 1}"
    raise ValueError(kind)


def aggregate_by_period(
    trades: Iterable[dict[str, object]], kind: str
) -> dict[str, float]:
    grouped: defaultdict[str, float] = defaultdict(float)
    for trade in trades:
        daily = trade.get("daily_pnl")
        if isinstance(daily, dict):
            for day, value in daily.items():
                timestamp_ms = int(
                    datetime.fromisoformat(str(day)).replace(tzinfo=timezone.utc).timestamp()
                    * 1000
                )
                grouped[_period(timestamp_ms, kind)] += float(value)
        else:
            grouped[_period(int(trade["exit_time_ms"]), kind)] += float(trade["net_pnl"])
    return dict(sorted(grouped.items()))


def max_drawdown(pnl_series: Iterable[float]) -> float:
    equity = np.cumsum(np.asarray(list(pnl_series), dtype=np.float64))
    if equity.size == 0:
        return 0.0
    equity = np.concatenate(([0.0], equity))
    running_peak = np.maximum.accumulate(equity)
    return float(np.max(running_peak - equity))


def expected_shortfall_975(pnl_series: Iterable[float], capital: float) -> float:
    pnl = np.asarray(list(pnl_series), dtype=np.float64)
    if pnl.size == 0:
        return 0.0
    count = max(1, ceil(0.025 * pnl.size))
    return float(max(0.0, -np.mean(np.sort(pnl)[:count]) / capital))


def bootstrap_ruin_probability(
    daily_pnl: Iterable[float],
    *,
    capital: float,
    ruin_fraction: float = 0.20,
    paths: int = 5000,
    horizon_days: int = 365,
    block_days: int = 7,
    seed: int = 330033,
) -> float:
    pnl = np.asarray(list(daily_pnl), dtype=np.float64)
    if pnl.size == 0:
        return 1.0
    rng = np.random.default_rng(seed)
    threshold = -capital * ruin_fraction
    ruined = 0
    blocks_needed = ceil(horizon_days / block_days)
    for _ in range(paths):
        path_parts = []
        for _block in range(blocks_needed):
            start = int(rng.integers(0, pnl.size))
            indexes = (start + np.arange(block_days)) % pnl.size
            path_parts.append(pnl[indexes])
        path = np.concatenate(path_parts)[:horizon_days]
        if np.min(np.cumsum(path)) <= threshold:
            ruined += 1
    return ruined / paths


def trade_metrics(
    trades: list[dict[str, object]],
    *,
    capital: float = 100_000.0,
    split_midpoint_ms: int | None = None,
    include_bootstrap: bool = False,
) -> dict[str, object]:
    pnls = np.asarray([float(row["net_pnl"]) for row in trades], dtype=np.float64)
    positive = pnls[pnls > 0]
    negative = pnls[pnls < 0]
    gross_profit = float(positive.sum()) if positive.size else 0.0
    gross_loss = float(-negative.sum()) if negative.size else 0.0
    net = float(pnls.sum()) if pnls.size else 0.0
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else (None if gross_profit else 0.0)
    by_day = aggregate_by_period(trades, "day")
    by_week = aggregate_by_period(trades, "week")
    by_month = aggregate_by_period(trades, "month")
    by_quarter = aggregate_by_period(trades, "quarter")
    by_symbol: defaultdict[str, float] = defaultdict(float)
    for row in trades:
        by_symbol[str(row["symbol"])] += float(row["net_pnl"])
    best_trade = float(max(pnls, default=0.0))
    best_day = max(by_day.values(), default=0.0)
    best_week = max(by_week.values(), default=0.0)
    best_month = max(by_month.values(), default=0.0)
    best_symbol = max(by_symbol.values(), default=0.0)
    result: dict[str, object] = {
        "campaigns": int(pnls.size),
        "net_pnl": net,
        "net_return_fraction": net / capital,
        "expectancy": float(pnls.mean()) if pnls.size else 0.0,
        "profit_factor": profit_factor,
        "win_rate": float(np.mean(pnls > 0)) if pnls.size else 0.0,
        "gross_profit": gross_profit,
        "gross_loss": gross_loss,
        "max_drawdown": max_drawdown(by_day.values()),
        "max_drawdown_fraction": max_drawdown(by_day.values()) / capital,
        "expected_shortfall_975_daily_fraction": expected_shortfall_975(by_day.values(), capital),
        "positive_quarters": int(sum(value > 0 for value in by_quarter.values())),
        "quarters_observed": len(by_quarter),
        "leave_best_trade_pnl": net - best_trade,
        "leave_best_day_pnl": net - best_day,
        "leave_best_week_pnl": net - best_week,
        "leave_best_month_pnl": net - best_month,
        "leave_best_symbol_pnl": net - best_symbol,
        "max_single_month_share": best_month / net if net > 0 else None,
        "max_single_symbol_share": best_symbol / net if net > 0 else None,
        "pnl_by_symbol": dict(sorted(by_symbol.items())),
        "pnl_by_quarter": by_quarter,
    }
    if split_midpoint_ms is not None:
        midpoint_day = datetime.fromtimestamp(split_midpoint_ms / 1000, tz=timezone.utc).date()
        first = 0.0
        for row in trades:
            daily = row.get("daily_pnl")
            if isinstance(daily, dict):
                first += sum(
                    float(value)
                    for day, value in daily.items()
                    if datetime.fromisoformat(str(day)).date() < midpoint_day
                )
            elif int(row["exit_time_ms"]) < split_midpoint_ms:
                first += float(row["net_pnl"])
        second = net - first
        result["chronological_halves_pnl"] = [first, second]
    if include_bootstrap:
        result["annual_risk_of_ruin"] = bootstrap_ruin_probability(
            by_day.values(), capital=capital
        )
    return result
