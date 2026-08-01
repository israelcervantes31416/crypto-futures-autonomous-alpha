"""Bounded multi-horizon research on causal daily DEVELOPMENT caches.

The simulator builds overlapping sleeves so a 14-day candidate is not judged
on an arbitrary 14-day phase.  Total intended gross exposure is capped at 50%
of reference capital; each daily vintage receives ``gross / hold_days``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass
from math import ceil
from pathlib import Path

import numpy as np

from .core import CostModel, ExecutionConfig, FillResult
REFERENCE_CAPITAL = 100_000.0
GROSS_FRACTION = 0.50
# A daily order is submitted for the third posterior 15-minute open.  Size and
# impact must therefore be bounded by that bar's liquidity, not by daily volume.
# Only 0.25% of the trailing 10th-percentile execution-bar volume is allocated;
# this leaves an 8x buffer beneath the hard 2% participation ceiling.
LIQUIDITY_SIZING_FRACTION = 0.0025
DAY_MS = 86_400_000


@dataclass(frozen=True)
class Candidate:
    family: str
    signal: str
    lookback_days: int
    hold_days: int
    legs_per_side: int = 0
    gross_fraction: float = GROSS_FRACTION
    liquidity_sizing_fraction: float = LIQUIDITY_SIZING_FRACTION

    @property
    def identity(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))

    @property
    def candidate_hash(self) -> str:
        return hashlib.sha256(self.identity.encode("ascii")).hexdigest()

    @property
    def candidate_id(self) -> str:
        return f"MH-{self.candidate_hash[:12]}"


def candidate_space() -> list[Candidate]:
    rows: list[Candidate] = []
    for lookback in (3, 7, 14, 28, 56, 112):
        for hold in (1, 3, 7, 14):
            for legs in (2, 4):
                rows.append(Candidate("XS_MOMENTUM", "MOMENTUM", lookback, hold, legs))
    for lookback in (1, 3, 7, 14):
        for hold in (1, 3, 7):
            for legs in (2, 4):
                rows.append(Candidate("XS_REVERSAL", "REVERSAL", lookback, hold, legs))
    for lookback in (3, 7, 14, 28, 56):
        for hold in (1, 3, 7, 14):
            for legs in (2, 4):
                rows.append(Candidate("XS_CARRY", "CARRY", lookback, hold, legs))
    for lookback in (3, 7, 14, 28):
        for hold in (1, 3, 7):
            for legs in (2, 4):
                rows.append(Candidate("XS_PREMIUM", "PREMIUM", lookback, hold, legs))
    for lookback in (14, 28, 56):
        for hold in (3, 7, 14):
            for legs in (2, 4):
                rows.append(Candidate("XS_HYBRID", "MOMENTUM_CARRY", lookback, hold, legs))
    for lookback in (7, 14, 28, 56, 112):
        for hold in (1, 3, 7, 14):
            rows.append(Candidate("TS_MOMENTUM", "TS_MOMENTUM", lookback, hold))
    for signal in ("FLOW_MOMENTUM", "FLOW_REVERSAL"):
        for lookback in (3, 7, 14):
            for hold in (1, 3, 7):
                for legs in (2, 4):
                    rows.append(Candidate("XS_TAKER_FLOW", signal, lookback, hold, legs))
    for lookback in (7, 14, 28):
        for hold in (3, 7, 14):
            for legs in (2, 4):
                rows.append(
                    Candidate(
                        "XS_FLOW_SURPRISE", "FLOW_SURPRISE", lookback, hold, legs
                    )
                )
    for signal in (
        "TREND_TSTAT",
        "PATH_EFFICIENCY",
        "BREAKOUT",
        "IDIO_TREND",
    ):
        for lookback in (14, 28, 56):
            for hold in (7, 14, 28):
                for legs in (2, 4):
                    rows.append(
                        Candidate(
                            "XS_QUALITY_TREND", signal, lookback, hold, legs
                        )
                    )
    return rows


def _execution() -> ExecutionConfig:
    return ExecutionConfig(
        fee_bps=5.5,
        half_spread_bps=1.0,
        slippage_bps=1.5,
        impact_coefficient=1.0,
        participation_cap=0.02,
        latency_bars=3,
    )


def _zscore(values: np.ndarray, available: np.ndarray) -> np.ndarray:
    result = np.full_like(values, np.nan, dtype=np.float64)
    sample = values[available]
    if sample.size < 2:
        return result
    scale = float(np.std(sample, ddof=0))
    if not np.isfinite(scale) or scale <= 0:
        return result
    result[available] = (sample - float(np.mean(sample))) / scale
    return result


def _rolling_sum_at(values: np.ndarray, end: int, window: int) -> np.ndarray:
    segment = values[end - window + 1 : end + 1]
    finite = np.isfinite(segment)
    result = np.where(finite, segment, 0.0).sum(axis=0)
    result[finite.sum(axis=0) < max(1, int(0.9 * window))] = np.nan
    return result


def _rolling_mean_at(values: np.ndarray, end: int, window: int) -> np.ndarray:
    segment = values[end - window + 1 : end + 1]
    finite = np.isfinite(segment)
    count = finite.sum(axis=0)
    result = np.divide(
        np.where(finite, segment, 0.0).sum(axis=0),
        count,
        out=np.full(values.shape[1], np.nan),
        where=count >= max(1, int(0.9 * window)),
    )
    return result


def _score(candidate: Candidate, data: dict[str, np.ndarray], decision: int) -> np.ndarray:
    close = data["close"]
    lookback = candidate.lookback_days
    momentum = np.full(close.shape[1], np.nan, dtype=np.float64)
    current = close[decision]
    past = close[decision - lookback]
    valid = np.isfinite(current) & np.isfinite(past) & (current > 0) & (past > 0)
    momentum[valid] = np.log(current[valid] / past[valid])
    if candidate.signal.startswith("RANDOM_"):
        control_seed = int(candidate.signal.removeprefix("RANDOM_"))
        rng = np.random.default_rng(control_seed + 1_000_003 * decision)
        return rng.standard_normal(close.shape[1])
    if candidate.signal in {"MOMENTUM", "TS_MOMENTUM"}:
        return momentum
    if candidate.signal == "REVERSAL":
        return -momentum
    if candidate.signal == "CARRY":
        return -_rolling_sum_at(data["funding_rate"], decision, lookback)
    if candidate.signal == "CARRY_REVERSED":
        return _rolling_sum_at(data["funding_rate"], decision, lookback)
    if candidate.signal == "PREMIUM":
        return -_rolling_mean_at(data["premium_close"], decision, lookback)
    if candidate.signal == "MOMENTUM_CARRY":
        available = np.flatnonzero(np.isfinite(momentum))
        carry = -_rolling_sum_at(data["funding_rate"], decision, lookback)
        joint = np.flatnonzero(np.isfinite(momentum) & np.isfinite(carry))
        return _zscore(momentum, joint) + _zscore(carry, joint)
    if candidate.signal in {
        "TREND_TSTAT",
        "PATH_EFFICIENCY",
        "BREAKOUT",
        "IDIO_TREND",
        "IDIO_TREND_REVERSED",
    }:
        price_segment = close[decision - lookback : decision + 1]
        valid_prices = np.isfinite(price_segment) & (price_segment > 0)
        log_prices = np.where(valid_prices, np.log(price_segment), np.nan)
        returns = np.diff(log_prices, axis=0)
        valid_returns = np.isfinite(returns)
        minimum = max(2, int(0.9 * lookback))
        count = valid_returns.sum(axis=0)
        summed = np.where(valid_returns, returns, 0.0).sum(axis=0)
        if candidate.signal == "PATH_EFFICIENCY":
            travelled = np.where(valid_returns, np.abs(returns), 0.0).sum(axis=0)
            return np.divide(
                summed,
                travelled,
                out=np.full(close.shape[1], np.nan),
                where=(count >= minimum) & (travelled > 0),
            )
        if candidate.signal == "BREAKOUT":
            highs = data["high"][decision - lookback + 1 : decision + 1]
            lows = data["low"][decision - lookback + 1 : decision + 1]
            rolling_high = np.max(
                np.where(np.isfinite(highs), highs, -np.inf), axis=0
            )
            rolling_low = np.min(
                np.where(np.isfinite(lows), lows, np.inf), axis=0
            )
            width = rolling_high - rolling_low
            return np.divide(
                2.0 * current - rolling_high - rolling_low,
                width,
                out=np.full(close.shape[1], np.nan),
                where=(count >= minimum) & np.isfinite(width) & (width > 0),
            )
        if candidate.signal == "TREND_TSTAT":
            y = log_prices[1:]
            x = np.arange(lookback, dtype=np.float64)
            score = np.full(close.shape[1], np.nan, dtype=np.float64)
            for column in np.flatnonzero(count >= minimum):
                mask = np.isfinite(y[:, column])
                xc = x[mask] - float(np.mean(x[mask]))
                yc = y[mask, column] - float(np.mean(y[mask, column]))
                sxx = float(np.dot(xc, xc))
                if sxx <= 0 or mask.sum() < 4:
                    continue
                slope = float(np.dot(xc, yc) / sxx)
                residual = yc - slope * xc
                variance = float(np.dot(residual, residual) / (mask.sum() - 2))
                if variance > 0:
                    score[column] = slope / np.sqrt(variance / sxx)
            return score
        # Beta-adjusted cumulative return against the causal cross-sectional
        # median market return.  No fitted intercept is removed, because the
        # residual drift itself is the signal of interest.
        membership = data["membership"][decision - lookback + 1 : decision + 1]
        market_returns = np.full(lookback, np.nan, dtype=np.float64)
        for offset in range(lookback):
            available = membership[offset] & valid_returns[offset]
            if np.any(available):
                market_returns[offset] = float(np.median(returns[offset, available]))
        score = np.full(close.shape[1], np.nan, dtype=np.float64)
        for column in np.flatnonzero(count >= minimum):
            mask = valid_returns[:, column] & np.isfinite(market_returns)
            if mask.sum() < minimum:
                continue
            asset = returns[mask, column]
            market = market_returns[mask]
            market_centered = market - market.mean()
            denominator = float(np.dot(market_centered, market_centered))
            beta = (
                float(np.dot(asset - asset.mean(), market_centered) / denominator)
                if denominator > 0
                else 0.0
            )
            residual = asset - beta * market
            scale = float(np.std(residual, ddof=0))
            if scale > 0:
                score[column] = float(residual.sum() / (scale * np.sqrt(mask.sum())))
        return -score if candidate.signal == "IDIO_TREND_REVERSED" else score
    flow = _rolling_mean_at(data["taker_imbalance"], decision, lookback)
    if candidate.signal == "FLOW_MOMENTUM":
        return flow
    if candidate.signal == "FLOW_REVERSAL":
        return -flow
    if candidate.signal in {"FLOW_SURPRISE", "FLOW_SURPRISE_REVERSED"}:
        long_window = max(56, 4 * lookback)
        short_mean = flow
        long_mean = _rolling_mean_at(data["taker_imbalance"], decision, long_window)
        segment = data["taker_imbalance"][decision - long_window + 1 : decision + 1]
        finite = np.isfinite(segment)
        count = finite.sum(axis=0)
        centered = np.where(finite, segment - long_mean, 0.0)
        variance = np.divide(
            np.square(centered).sum(axis=0),
            count,
            out=np.full(close.shape[1], np.nan),
            where=count >= int(0.9 * long_window),
        )
        scale = np.sqrt(variance)
        surprise = np.divide(
            short_mean - long_mean,
            scale,
            out=np.full(close.shape[1], np.nan),
            where=np.isfinite(scale) & (scale > 0),
        )
        return -surprise if candidate.signal == "FLOW_SURPRISE_REVERSED" else surprise
    raise KeyError(candidate.signal)


def _known_liquidity_bound(
    execution_quote_volume: np.ndarray,
    decision: int,
    column: int,
    fraction: float,
) -> float:
    history = execution_quote_volume[max(0, decision - 19) : decision + 1, column]
    finite = history[np.isfinite(history) & (history > 0)]
    if finite.size < 10:
        return 0.0
    return float(np.quantile(finite, 0.10)) * fraction


def _apply_exit(
    model: CostModel,
    *,
    side: int,
    quantity: float,
    reference: float,
    known_volume: float | None,
) -> FillResult:
    fill = model.taker_fill(
        side=-side,
        requested_quantity=quantity,
        reference_price=reference,
        known_quote_volume=known_volume,
        enforce_capacity=False,
    )
    assert fill is not None
    return fill


def _daily_leg_pnl(
    *,
    data: dict[str, np.ndarray],
    column: int,
    entry_day: int,
    exit_day: int,
    signed_quantity: float,
    entry: FillResult,
    exit_fill: FillResult,
) -> np.ndarray:
    close = data["close"][:, column]
    daily = np.zeros(exit_day - entry_day + 1, dtype=np.float64)
    for offset, day in enumerate(range(entry_day, exit_day + 1)):
        if day == entry_day:
            start_price = entry.price
        else:
            start_price = float(close[day - 1])
        if day == exit_day:
            end_price = exit_fill.price
        else:
            end_price = float(close[day])
        if not np.isfinite(start_price) or not np.isfinite(end_price):
            raise RuntimeError("non-finite daily mark inside an open campaign")
        pnl = signed_quantity * (end_price - start_price)
        if day == entry_day:
            pnl -= entry.fee
            funding_per_unit = data["funding_cash_after_entry_per_unit"][day, column]
        elif day == exit_day:
            funding_per_unit = data["funding_cash_before_exit_per_unit"][day, column]
        else:
            funding_per_unit = data["funding_cash_full_per_unit"][day, column]
        if day == exit_day:
            pnl -= exit_fill.fee
        if np.isfinite(funding_per_unit):
            pnl += signed_quantity * float(funding_per_unit)
        daily[offset] = pnl
    return daily


def _group_sum(labels: np.ndarray, values: np.ndarray) -> dict[str, float]:
    unique, inverse = np.unique(labels, return_inverse=True)
    sums = np.bincount(inverse, weights=values)
    return {str(label): float(value) for label, value in zip(unique, sums)}


def _economic_metrics(
    campaign_nets: list[float],
    daily: np.ndarray,
    day_ms: np.ndarray,
    reference_capital: float = REFERENCE_CAPITAL,
) -> dict[str, object]:
    campaigns = np.asarray(campaign_nets, dtype=np.float64)
    active = np.flatnonzero(np.cumsum(np.abs(daily)) > 0)
    first = int(active[0]) if active.size else 0
    daily_sample = daily[first:]
    days = day_ms.astype("datetime64[ms]").astype("datetime64[D]")
    months = days.astype("datetime64[M]").astype(str)
    weeks = days.astype("datetime64[W]").astype(str)
    years = days.astype("datetime64[Y]").astype(str)
    month_number = (
        days.astype("datetime64[M]").astype(np.int64) % 12
    )
    year_number = days.astype("datetime64[Y]").astype(np.int64) + 1970
    quarters = np.asarray(
        [f"{year}-Q{month // 3 + 1}" for year, month in zip(year_number, month_number)]
    )
    by_month = _group_sum(months[first:], daily_sample)
    by_week = _group_sum(weeks[first:], daily_sample)
    by_quarter = _group_sum(quarters[first:], daily_sample)
    by_year = _group_sum(years[first:], daily_sample)
    net = float(daily_sample.sum())
    gross_profit = float(campaigns[campaigns > 0].sum()) if campaigns.size else 0.0
    gross_loss = float(-campaigns[campaigns < 0].sum()) if campaigns.size else 0.0
    cumulative = np.concatenate(([0.0], np.cumsum(daily_sample)))
    drawdown = float(np.max(np.maximum.accumulate(cumulative) - cumulative))
    worst_count = max(1, ceil(0.025 * max(1, daily_sample.size)))
    expected_shortfall = (
        float(max(0.0, -np.mean(np.sort(daily_sample)[:worst_count]) / reference_capital))
        if daily_sample.size
        else 0.0
    )
    midpoint = daily.size // 2
    halves = [float(daily[:midpoint].sum()), float(daily[midpoint:].sum())]
    best_campaign = float(max(campaigns, default=0.0))
    best_day = float(max(daily_sample, default=0.0))
    best_week = max(by_week.values(), default=0.0)
    best_month = max(by_month.values(), default=0.0)
    return {
        "campaigns": int(campaigns.size),
        "net_pnl": net,
        "net_return_fraction": net / reference_capital,
        "expectancy": float(np.mean(campaigns)) if campaigns.size else 0.0,
        "profit_factor": gross_profit / gross_loss if gross_loss > 0 else None,
        "win_rate": float(np.mean(campaigns > 0)) if campaigns.size else 0.0,
        "max_drawdown": drawdown,
        "max_drawdown_fraction": drawdown / reference_capital,
        "expected_shortfall_975_daily_fraction": expected_shortfall,
        "chronological_halves_pnl": halves,
        "positive_quarters": int(sum(value > 0 for value in by_quarter.values())),
        "quarters_observed": len(by_quarter),
        "leave_best_trade_pnl": net - best_campaign,
        "leave_best_day_pnl": net - best_day,
        "leave_best_week_pnl": net - best_week,
        "leave_best_month_pnl": net - best_month,
        "max_single_month_share": best_month / net if net > 0 else None,
        "pnl_by_quarter": by_quarter,
        "pnl_by_year": by_year,
    }


def simulate(
    candidate: Candidate,
    data: dict[str, np.ndarray],
    daily_output: np.ndarray | None = None,
    execution_config: ExecutionConfig | None = None,
    reference_capital: float = REFERENCE_CAPITAL,
    ledger_output: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    if not np.isfinite(reference_capital) or reference_capital <= 0:
        raise ValueError("reference_capital must be finite and positive")
    model = CostModel(execution_config or _execution())
    symbols = [str(value) for value in data["symbols"]]
    n_days = data["day_ms"].size
    campaign_nets: list[float] = []
    daily_total = np.zeros(n_days, dtype=np.float64)
    symbol_pnl = np.zeros(len(symbols), dtype=np.float64)
    total_entry_notional = 0.0
    total_exit_notional = 0.0
    capacity_scaled = 0
    realized_capacity_scaled = 0
    capacity_breaches = 0
    data_invalid_exits = 0
    trade_start_ms = (
        int(np.asarray(data["trade_start_ms"]).item())
        if "trade_start_ms" in data
        else None
    )

    signal_history = (
        max(56, 4 * candidate.lookback_days)
        if candidate.signal in {"FLOW_SURPRISE", "FLOW_SURPRISE_REVERSED"}
        else candidate.lookback_days
    )
    first_entry = max(signal_history + 20, 21)
    for entry_day in range(first_entry, n_days - candidate.hold_days):
        if trade_start_ms is not None and int(data["day_ms"][entry_day]) < trade_start_ms:
            continue
        decision = entry_day - 1
        score = _score(candidate, data, decision)
        eligible = (
            data["membership"][decision]
            & np.isfinite(score)
            & np.isfinite(data["execution_open"][entry_day])
            & (data["execution_open"][entry_day] > 0)
            & np.isfinite(data["quote_volume"][decision])
            & (data["quote_volume"][decision] > 0)
        )
        available = np.flatnonzero(eligible)
        selections: list[tuple[int, int]] = []
        if candidate.signal == "TS_MOMENTUM":
            for column in available:
                if score[column] != 0:
                    selections.append((int(column), 1 if score[column] > 0 else -1))
        else:
            k = candidate.legs_per_side
            if available.size < 2 * k:
                continue
            ranked = available[np.argsort(score[available], kind="stable")]
            selections.extend((int(column), -1) for column in ranked[:k])
            selections.extend((int(column), 1) for column in ranked[-k:])
        if not selections:
            continue
        sleeve_notional = (
            reference_capital * candidate.gross_fraction / candidate.hold_days
        )
        base_leg_notional = sleeve_notional / len(selections)
        # Use one common notional across all long and short legs.  Independent
        # clipping would turn an intended market-neutral vintage into an
        # accidental directional bet whenever only one leg is capacity-bound.
        liquidity_bounds = [
            _known_liquidity_bound(
                data["execution_quote_volume"],
                decision,
                column,
                candidate.liquidity_sizing_fraction,
            )
            for column, _ in selections
        ]
        target_notional = min([base_leg_notional, *liquidity_bounds])
        if target_notional <= 0:
            continue
        if target_notional + 1e-9 < base_leg_notional:
            capacity_scaled += len(selections)
        realized_entry_volumes = [
            float(data["execution_quote_volume"][entry_day, column])
            for column, _ in selections
        ]
        if any(
            not np.isfinite(volume) or volume <= 0
            for volume in realized_entry_volumes
        ):
            continue
        execution_leg_notional = min(
            target_notional,
            min(realized_entry_volumes) * model.config.participation_cap,
        )
        if execution_leg_notional <= 0:
            continue
        if execution_leg_notional + 1e-9 < target_notional:
            realized_capacity_scaled += len(selections)
        campaign_net = 0.0
        campaign_leg_count = 0
        for column, side in selections:
            invalid_exit = False
            entry_reference = float(data["execution_open"][entry_day, column])
            # The bar's realized volume is used only by the fill/capacity model;
            # ex-ante sizing above depends exclusively on trailing observed bars.
            known_entry_volume = float(
                data["execution_quote_volume"][entry_day, column]
            )
            entry = model.taker_fill(
                side=side,
                requested_quantity=execution_leg_notional / entry_reference,
                reference_price=entry_reference,
                known_quote_volume=known_entry_volume,
                enforce_capacity=True,
            )
            if entry is None:
                continue
            intended_exit = entry_day + candidate.hold_days
            exit_day = intended_exit
            path_closes = data["close"][entry_day:intended_exit, column]
            invalid_path = np.flatnonzero(~np.isfinite(path_closes) | (path_closes <= 0))
            if invalid_path.size:
                # Missing data is observed only after the last valid close.
                # Since that exact close was no longer executable, apply a
                # deliberately adverse 10% emergency-exit penalty there.
                last_valid_offset = max(0, int(invalid_path[0]) - 1)
                exit_day = entry_day + last_valid_offset
                last_close = float(data["close"][exit_day, column])
                if not np.isfinite(last_close) or last_close <= 0:
                    last_close = entry_reference
                exit_reference = last_close * (0.90 if side > 0 else 1.10)
                data_invalid_exits += 1
                invalid_exit = True
            else:
                exit_reference = float(data["execution_open"][exit_day, column])
            if not np.isfinite(exit_reference) or exit_reference <= 0:
                valid_days = np.flatnonzero(
                    np.isfinite(data["close"][entry_day:intended_exit, column])
                    & (data["close"][entry_day:intended_exit, column] > 0)
                )
                if not valid_days.size:
                    continue
                exit_day = entry_day + int(valid_days[-1])
                last_close = float(data["close"][exit_day, column])
                exit_reference = last_close * (0.90 if side > 0 else 1.10)
                data_invalid_exits += 1
                invalid_exit = True
            known_exit_volume = float(
                data["execution_quote_volume"][exit_day, column]
            )
            known_exit_volume = (
                known_exit_volume
                if np.isfinite(known_exit_volume) and known_exit_volume > 0
                else None
            )
            quantity = abs(entry.signed_quantity)
            if (
                known_exit_volume
                and quantity * exit_reference / known_exit_volume
                > model.config.participation_cap
            ):
                capacity_breaches += 1
            exit_fill = _apply_exit(
                model,
                side=side,
                quantity=quantity,
                reference=exit_reference,
                known_volume=known_exit_volume,
            )
            signed_quantity = entry.signed_quantity
            daily = _daily_leg_pnl(
                data=data,
                column=column,
                entry_day=entry_day,
                exit_day=exit_day,
                signed_quantity=signed_quantity,
                entry=entry,
                exit_fill=exit_fill,
            )
            funding = 0.0
            for day in range(entry_day, exit_day + 1):
                if day == entry_day:
                    per_unit = data["funding_cash_after_entry_per_unit"][day, column]
                elif day == exit_day:
                    per_unit = data["funding_cash_before_exit_per_unit"][day, column]
                else:
                    per_unit = data["funding_cash_full_per_unit"][day, column]
                if np.isfinite(per_unit):
                    funding += signed_quantity * float(per_unit)
            net = (
                signed_quantity * (exit_fill.price - entry.price)
                - entry.fee
                - exit_fill.fee
                + funding
            )
            if abs(float(daily.sum()) - net) > 1e-6:
                raise AssertionError("daily leg PnL does not reconcile")
            if ledger_output is not None:
                ledger_output.append(
                    {
                        "candidate_id": candidate.candidate_id,
                        "campaign_entry_day_ms": int(data["day_ms"][entry_day]),
                        "decision_day_ms": int(data["day_ms"][decision]),
                        "exit_day_ms": int(data["day_ms"][exit_day]),
                        "symbol": symbols[column],
                        "side": side,
                        "quantity": signed_quantity,
                        "entry_reference": entry.reference_price,
                        "entry_price": entry.price,
                        "exit_reference": exit_fill.reference_price,
                        "exit_price": exit_fill.price,
                        "entry_notional": entry.executed_notional,
                        "exit_notional": exit_fill.executed_notional,
                        "entry_fee": entry.fee,
                        "exit_fee": exit_fill.fee,
                        "spread_cost": entry.spread_cost + exit_fill.spread_cost,
                        "slippage_cost": entry.slippage_cost + exit_fill.slippage_cost,
                        "impact_cost": entry.impact_cost + exit_fill.impact_cost,
                        "funding": funding,
                        "net_pnl": net,
                        "daily_reconciled_pnl": float(daily.sum()),
                        "entry_participation": entry.participation,
                        "exit_participation": exit_fill.participation,
                        "emergency_data_exit": invalid_exit,
                    }
                )
            daily_total[entry_day : exit_day + 1] += daily
            symbol_pnl[column] += net
            campaign_net += net
            campaign_leg_count += 1
            total_entry_notional += entry.executed_notional
            total_exit_notional += exit_fill.executed_notional
        if campaign_leg_count:
            campaign_nets.append(float(campaign_net))

    if daily_output is not None:
        if daily_output.shape != daily_total.shape:
            raise ValueError("daily_output shape does not match the dataset")
        daily_output[:] = daily_total
    metrics = _economic_metrics(
        campaign_nets, daily_total, data["day_ms"], reference_capital
    )
    years = dict(metrics["pnl_by_year"])
    years_positive = sum(value > 0 for value in years.values())
    median_year = float(np.median(list(years.values()))) if years else 0.0
    symbol_map = {
        symbol: float(value)
        for symbol, value in zip(symbols, symbol_pnl)
        if abs(value) > 1e-12
    }
    net = float(metrics["net_pnl"])
    best_symbol = max(symbol_map.values(), default=0.0)
    robust_score = (
        median_year
        + 0.20 * float(metrics["net_pnl"])
        - 0.50 * float(metrics["max_drawdown"])
        - 1000.0 * (len(years) - years_positive)
        - 1_000_000.0 * capacity_breaches
    )
    return {
        "candidate_id": candidate.candidate_id,
        "candidate_hash": candidate.candidate_hash,
        "parameters": asdict(candidate),
        "robust_score": robust_score,
        "metrics": metrics,
        "stability": {
            "pnl_by_year": years,
            "years_positive": years_positive,
            "years_total": len(years),
            "median_year_pnl": median_year,
            "pnl_by_symbol": dict(sorted(symbol_map.items())),
            "leave_best_symbol_pnl": net - best_symbol,
            "max_single_symbol_share": best_symbol / net if net > 0 else None,
        },
        "execution": {
            "capacity_scaled_entries": capacity_scaled,
            "realized_capacity_scaled_entries": realized_capacity_scaled,
            "capacity_breaches": capacity_breaches,
            "data_invalid_exits": data_invalid_exits,
            "entry_notional": total_entry_notional,
            "exit_notional": total_exit_notional,
            "annualized_turnover_fraction": (
                (total_entry_notional + total_exit_notional)
                / reference_capital
                / max(1.0, data["day_ms"].size / 365.25)
            ),
            "intended_max_gross_fraction": candidate.gross_fraction,
            "per_symbol_exposure_bound": (
                candidate.gross_fraction / (2 * candidate.legs_per_side)
                if candidate.legs_per_side
                else None
            ),
        },
    }


def run(
    cache: Path, output: Path | None, families: set[str] | None = None
) -> dict[str, object]:
    with np.load(cache, allow_pickle=False) as source:
        data = {key: source[key] for key in source.files}
    candidates = [
        candidate
        for candidate in candidate_space()
        if not families or candidate.family in families
    ]
    if not candidates:
        raise ValueError("family filter selected no candidates")
    rows = [simulate(candidate, data) for candidate in candidates]
    rows.sort(key=lambda row: float(row["robust_score"]), reverse=True)
    cache_sha256 = hashlib.sha256(cache.read_bytes()).hexdigest()
    days = data["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT",
        "dataset": f"daily_cache:{cache_sha256}",
        "daily_cache_sha256": cache_sha256,
        "period": [str(days[0]), str(days[-1])],
        "candidate_budget": len(candidates),
        "families": sorted({candidate.family for candidate in candidates}),
        "candidates_executed": len(rows),
        "costs": {
            "fee_bps_per_side": 5.5,
            "half_spread_bps": 1.0,
            "slippage_bps_per_side": 1.5,
            "impact": "10 * sqrt(causal_participation) bps",
            "execution_latency": "third posterior 15-minute open",
        },
        "portfolio": {
            "reference_capital": REFERENCE_CAPITAL,
            "gross_fraction": GROSS_FRACTION,
            "overlapping_vintages": True,
            "liquidity_sizing_fraction_of_trailing_p10_execution_bar_quote_volume": LIQUIDITY_SIZING_FRACTION,
            "leverage": False,
        },
        "sealed_files_opened": 0,
        "confirmation_opened": False,
        "candidates": rows,
    }
    encoded = json.dumps(result, indent=2, sort_keys=True, allow_nan=False)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(encoded + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=Path("data/derived/b24/train_daily.npz"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--family", action="append")
    args = parser.parse_args()
    result = run(args.cache, args.output, set(args.family) if args.family else None)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
