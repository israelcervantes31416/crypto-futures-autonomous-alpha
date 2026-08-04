"""Frozen conditional partially hedged BTC spot/perpetual replay."""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

import numpy as np

from alpha_engine.lineage_014_btc_long_flat import trend_signal
from alpha_engine.lineage_015_data import CONTRACT_SHA256, sha256_file


HOUR_MS = 3_600_000
DAY_MS = 24 * HOUR_MS
START_MS = int(np.datetime64("2021-01-01T00:00:00", "ms").astype(np.int64))
END_MS = int(np.datetime64("2024-12-31T23:00:00", "ms").astype(np.int64))


@dataclass(frozen=True)
class Costs:
    name: str
    spot_fee: float
    spot_slippage: float
    future_fee: float
    future_slippage: float


BASELINE = Costs("baseline", 0.0010, 0.0002, 0.0004, 0.0001)
ADVERSE = Costs("adverse", 0.0010, 0.0010, 0.0005, 0.0005)
ZERO = Costs("zero_cost", 0.0, 0.0, 0.0, 0.0)


def _load(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as source:
        return {key: source[key] for key in source.files}


def load_verified(root: Path) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], dict[int, float], dict[str, object]]:
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if manifest["contract_sha256"] != CONTRACT_SHA256 or manifest["observations_2025_or_later_acquired"]:
        raise ValueError("dataset boundary or contract mismatch")
    rows = {row["kind"]: row for row in manifest["artifacts"]}
    if set(rows) != {"spot_kline", "future_kline", "funding"}:
        raise ValueError("dataset artifact allowlist mismatch")
    loaded: dict[str, dict[str, np.ndarray]] = {}
    for kind, row in rows.items():
        path = root / row["relative_path"]
        if sha256_file(path) != row["sha256"]:
            raise ValueError(f"artifact checksum mismatch: {kind}")
        loaded[kind] = _load(path)
    funding: dict[int, float] = {}
    for raw_timestamp, raw_rate in zip(loaded["funding"]["timestamp_ms"], loaded["funding"]["rate"]):
        timestamp = int(raw_timestamp)
        remainder = timestamp % HOUR_MS
        if remainder <= 1_000:
            timestamp -= remainder
        elif HOUR_MS - remainder <= 1_000:
            timestamp += HOUR_MS - remainder
        else:
            raise ValueError("funding timestamp outside one-second tolerance")
        if timestamp in funding:
            raise ValueError("canonical funding duplicate")
        funding[timestamp] = float(raw_rate)
    return loaded["spot_kline"], loaded["future_kline"], funding, manifest


def _index(series: Mapping[str, np.ndarray], timestamp: int) -> int:
    times = series["open_time_ms"]
    index = int(np.searchsorted(times, timestamp))
    if index >= times.size or int(times[index]) != timestamp:
        raise ValueError(f"missing exact hourly bar at {timestamp}")
    return index


def _value(series: Mapping[str, np.ndarray], field: str, timestamp: int) -> float:
    return float(series[field][_index(series, timestamp)])


def complete_spot_marks(
    spot: Mapping[str, np.ndarray], *, end_ms: int = END_MS,
) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    """Fill nonsignal exchange gaps for marking, never for information."""
    times = np.asarray(spot["open_time_ms"], dtype=np.int64)
    if times.size == 0 or np.any(np.diff(times) <= 0):
        raise ValueError("spot timestamps must be nonempty and strictly increasing")
    expected = np.arange(int(times[0]), end_ms + HOUR_MS, HOUR_MS, dtype=np.int64)
    positions = np.searchsorted(times, expected)
    present = positions < times.size
    present[present] &= times[positions[present]] == expected[present]
    missing = expected[~present]
    if np.any((missing // HOUR_MS) % 24 == 23):
        raise ValueError("missing daily spot signal close")
    if missing.size:
        missing_indices = np.flatnonzero(~present)
        breaks = np.flatnonzero(np.diff(missing_indices) > 1)
        starts = np.concatenate(([0], breaks + 1))
        stops = np.concatenate((breaks + 1, [missing_indices.size]))
        if int(np.max(stops - starts)) > 24:
            raise ValueError("spot gap exceeds frozen 24-hour limit")
    previous = np.searchsorted(times, expected, side="right") - 1
    if np.any(previous[~present] < 0):
        raise ValueError("spot gap has no causal prior close")
    completed: dict[str, np.ndarray] = {"open_time_ms": expected}
    for field in ("open", "high", "low", "close"):
        values = np.empty(expected.size, dtype=np.float64)
        values[present] = np.asarray(spot[field], dtype=np.float64)[positions[present]]
        values[~present] = np.asarray(spot["close"], dtype=np.float64)[previous[~present]]
        completed[field] = values
    for field in ("volume", "quote_volume"):
        values = np.zeros(expected.size, dtype=np.float64)
        values[present] = np.asarray(spot[field], dtype=np.float64)[positions[present]]
        completed[field] = values
    return completed, {
        "spot_missing_hours": int(missing.size),
        "spot_missing_timestamps_ms": [int(value) for value in missing],
        "spot_gap_policy": "LAST_PUBLISHED_CLOSE_ZERO_VOLUME_NONSIGNAL_ONLY",
    }


def build_schedule(spot: Mapping[str, np.ndarray], *, delay_days: int = 0) -> dict[int, bool]:
    first_day = int(spot["open_time_ms"][0] // DAY_MS * DAY_MS)
    last_observed_day = int(spot["open_time_ms"][-1] // DAY_MS * DAY_MS)
    last_day = min(END_MS // DAY_MS * DAY_MS, last_observed_day)
    days = np.arange(first_day, last_day + DAY_MS, DAY_MS, dtype=np.int64)
    daily_close = np.asarray([_value(spot, "close", int(day + 23 * HOUR_MS)) for day in days])
    state = False
    schedule: dict[int, bool] = {}
    for day_index, day_value in enumerate(days):
        day = int(day_value)
        if day < START_MS or ((day // DAY_MS) + 3) % 7 != 0:
            continue
        signal_index = day_index - 1 - delay_days
        desired = trend_signal(daily_close, signal_index)
        if desired != state:
            schedule[day + HOUR_MS] = desired
            state = desired
    schedule[END_MS] = False
    return schedule


def simulate(
    spot: dict[str, np.ndarray],
    future: dict[str, np.ndarray],
    funding: dict[int, float],
    *,
    costs: Costs,
    delay_days: int = 0,
    zero_funding: bool = False,
    invert_funding: bool = False,
    hedge_fraction: float = 0.5,
) -> dict[str, object]:
    schedule = build_schedule(spot, delay_days=delay_days)
    hours = np.arange(START_MS, END_MS + HOUR_MS, HOUR_MS, dtype=np.int64)
    for series in (spot, future):
        first, last = _index(series, START_MS), _index(series, END_MS)
        if not np.array_equal(series["open_time_ms"][first : last + 1], hours):
            raise ValueError("missing internal hourly bar")

    active = False
    q_spot = 0.0
    q_future = 0.0
    spot_entry_cash = 0.0
    future_entry_fill = 0.0
    future_wallet = 50_000.0
    cumulative_realized = 0.0
    episode_funding = 0.0
    episodes: list[dict[str, float]] = []
    funding_total = 0.0
    spot_total = 0.0
    future_price_total = 0.0
    fee_total = 0.0
    equity_path: list[float] = []
    maximum_participation = 0.0
    capacity_breaches = 0
    minimum_buffer = math.inf

    for hour_index, timestamp_value in enumerate(hours):
        timestamp = int(timestamp_value)
        spot_open = _value(spot, "open", timestamp)
        future_open = _value(future, "open", timestamp)
        if active and timestamp in funding and not zero_funding:
            cash = -q_future * future_open * funding[timestamp]
            if invert_funding:
                cash *= -1.0
            future_wallet += cash
            episode_funding += cash
            funding_total += cash

        if timestamp in schedule and schedule[timestamp] != active:
            trade_notionals: list[tuple[Mapping[str, np.ndarray], float]] = []
            if active:
                spot_sell_fill = spot_open * (1.0 - costs.spot_slippage)
                spot_proceeds = q_spot * spot_sell_fill * (1.0 - costs.spot_fee)
                spot_pnl = spot_proceeds - spot_entry_cash
                future_exit_fill = future_open * (1.0 + costs.future_slippage)
                future_slip_pnl = q_future * (future_exit_fill - future_open)
                future_exit_fee = abs(q_future) * future_exit_fill * costs.future_fee
                future_wallet += future_slip_pnl - future_exit_fee
                future_price_total += future_slip_pnl
                fee_total += future_exit_fee
                trade_notionals = [
                    (spot, q_spot * spot_sell_fill),
                    (future, abs(q_future) * future_exit_fill),
                ]
                episode_pnl = spot_pnl + (future_wallet - 50_000.0)
                spot_total += spot_pnl
                episodes.append({"net_pnl_usd": episode_pnl, "funding_pnl_usd": episode_funding})
                cumulative_realized += episode_pnl
                active = False
                q_spot = q_future = 0.0
                future_wallet = 50_000.0
                episode_funding = 0.0
            else:
                spot_buy_fill = spot_open * (1.0 + costs.spot_slippage)
                spot_entry_cash = 50_000.0
                q_spot = spot_entry_cash / (spot_buy_fill * (1.0 + costs.spot_fee))
                future_entry_fill = future_open * (1.0 - costs.future_slippage)
                q_abs = min(hedge_fraction * q_spot, 25_000.0 / future_entry_fill)
                q_abs = math.floor(q_abs / 0.001) * 0.001
                q_future = -q_abs
                future_entry_fee = q_abs * future_entry_fill * costs.future_fee
                future_wallet = 50_000.0 - future_entry_fee + q_future * (future_open - future_entry_fill)
                future_price_total += q_future * (future_open - future_entry_fill)
                fee_total += future_entry_fee
                trade_notionals = [
                    (spot, q_spot * spot_buy_fill),
                    (future, abs(q_future) * future_entry_fill),
                ]
                active = True

            # Capacity is symmetric and uses the exact just-filled entry or
            # exit notional for each leg against the preceding closed hour.
            for series, notional in trade_notionals:
                prior = _value(series, "quote_volume", timestamp - HOUR_MS)
                participation = notional / prior if prior > 0 else math.inf
                maximum_participation = max(maximum_participation, participation)
                capacity_breaches += int(participation > 0.0025)

        if active:
            spot_equity = q_spot * spot_open
            total_equity = cumulative_realized + spot_equity + future_wallet
            high = _value(future, "high", timestamp)
            future_equity_high = future_wallet + q_future * (high - future_open)
            maintenance = abs(q_future) * high * 0.05
            if maintenance > 0:
                minimum_buffer = min(minimum_buffer, future_equity_high / maintenance)
        else:
            total_equity = 100_000.0 + cumulative_realized
        equity_path.append(total_equity)

        if active and hour_index + 1 < hours.size:
            next_timestamp = int(hours[hour_index + 1])
            next_future = _value(future, "open", next_timestamp)
            pnl = q_future * (next_future - future_open)
            future_wallet += pnl
            future_price_total += pnl

    if active:
        raise ValueError("force flat failed")
    equity = np.asarray(equity_path)
    day_labels = hours.astype("datetime64[ms]").astype("datetime64[D]")
    unique_days = np.unique(day_labels)
    daily_equity = np.asarray([equity[np.flatnonzero(day_labels == day)[-1]] for day in unique_days])
    daily_pnl = np.diff(np.concatenate(([100_000.0], daily_equity)))
    peaks = np.maximum.accumulate(np.concatenate(([100_000.0], equity)))
    drawdown = (peaks[1:] - equity) / peaks[1:]
    std = float(np.std(daily_pnl / 100_000.0, ddof=1))
    years = unique_days.astype("datetime64[Y]").astype(str)
    months = unique_days.astype("datetime64[M]").astype(str)
    quarters = np.asarray([f"{month[:4]}Q{(int(month[5:7]) - 1) // 3 + 1}" for month in months])
    year_pnl = {year: float(daily_pnl[years == year].sum()) for year in sorted(set(years))}
    quarter_pnl = {quarter: float(daily_pnl[quarters == quarter].sum()) for quarter in sorted(set(quarters))}
    split = int(np.searchsorted(unique_days, np.datetime64("2023-01-01", "D")))
    total = float(equity[-1] - 100_000.0)
    return {
        "net_pnl_usd": total,
        "annualized_return": total / 100_000.0 / 4.0,
        "daily_sharpe": float(np.mean(daily_pnl / 100_000.0) / std * np.sqrt(365.25)) if std > 0 else 0.0,
        "profit_factor": float(daily_pnl[daily_pnl > 0].sum() / -daily_pnl[daily_pnl < 0].sum()) if np.any(daily_pnl < 0) else 999.0,
        "maximum_drawdown_fraction": float(np.max(drawdown)),
        "chronological_half_pnl_usd": [float(daily_pnl[:split].sum()), float(daily_pnl[split:].sum())],
        "year_pnl_usd": year_pnl,
        "quarter_pnl_usd": quarter_pnl,
        "positive_years": sum(value > 0 for value in year_pnl.values()),
        "positive_quarters": sum(value > 0 for value in quarter_pnl.values()),
        "leave_best_year_pnl_usd": total - max(year_pnl.values()),
        "completed_episodes": len(episodes),
        "funding_pnl_usd": funding_total,
        "spot_pnl_usd": spot_total,
        "future_price_pnl_usd": future_price_total,
        "future_fees_usd": fee_total,
        "maximum_participation": maximum_participation,
        "capacity_breaches": capacity_breaches,
        "scalable_capital_usd": 100_000.0 * 0.0025 / maximum_participation if maximum_participation > 0 else 0.0,
        "minimum_maintenance_buffer": minimum_buffer if np.isfinite(minimum_buffer) else 0.0,
        "ledger_reconciliation_error_usd": total - sum(float(row["net_pnl_usd"]) for row in episodes),
        "episodes": episodes,
    }


def evaluate(root: Path) -> dict[str, object]:
    raw_spot, future, funding, _ = load_verified(root)
    spot, data_quality = complete_spot_marks(raw_spot)
    baseline = simulate(spot, future, funding, costs=BASELINE)
    adverse = simulate(spot, future, funding, costs=ADVERSE)
    zero = simulate(spot, future, funding, costs=BASELINE, zero_funding=True)
    inverted = simulate(spot, future, funding, costs=BASELINE, invert_funding=True)
    delayed = simulate(spot, future, funding, costs=ADVERSE, delay_days=7)
    benchmark = simulate(spot, future, funding, costs=BASELINE, hedge_fraction=0.0, zero_funding=True)
    floors = {
        "baseline_and_adverse_positive": baseline["net_pnl_usd"] > 0 and adverse["net_pnl_usd"] > 0,
        "baseline_annualized_at_least_8pct": baseline["annualized_return"] >= 0.08,
        "adverse_annualized_at_least_6pct": adverse["annualized_return"] >= 0.06,
        "baseline_sharpe_at_least_0_8": baseline["daily_sharpe"] >= 0.8,
        "baseline_profit_factor_at_least_1_15": baseline["profit_factor"] >= 1.15,
        "maximum_drawdown_at_most_20pct": baseline["maximum_drawdown_fraction"] <= 0.20,
        "both_halves_positive": all(value > 0 for value in baseline["chronological_half_pnl_usd"]),
        "at_least_3_positive_years": baseline["positive_years"] >= 3,
        "at_least_9_positive_quarters": baseline["positive_quarters"] >= 9,
        "at_least_3_episodes_and_leave_best_year": baseline["completed_episodes"] >= 3 and baseline["leave_best_year_pnl_usd"] > 0,
        "funding_and_zero_funding_positive": baseline["funding_pnl_usd"] > 0 and zero["net_pnl_usd"] > 0,
        "delayed_adverse_both_halves_positive": all(value > 0 for value in delayed["chronological_half_pnl_usd"]),
        "spot_benchmark_improvement": baseline["daily_sharpe"] >= benchmark["daily_sharpe"] + 0.10 and baseline["maximum_drawdown_fraction"] <= 0.75 * benchmark["maximum_drawdown_fraction"],
        "capacity_and_5m_scalability": baseline["capacity_breaches"] == 0 and baseline["scalable_capital_usd"] >= 5_000_000.0,
        "adverse_maintenance_buffer_at_least_10": adverse["minimum_maintenance_buffer"] >= 10.0,
        "funding_inversion_control": baseline["funding_pnl_usd"] > 0 and baseline["net_pnl_usd"] - inverted["net_pnl_usd"] >= 1.6 * baseline["funding_pnl_usd"],
        "ledger_reconciles": abs(baseline["ledger_reconciliation_error_usd"]) < 0.01,
    }
    floors = {key: bool(value) for key, value in floors.items()}
    return {
        "schema_version": "1.0", "candidate_id": "L015-BTC-SPOT50-PERP-SHORT25-SMA50-200",
        "phase": "DEVELOPMENT", "contract_sha256": CONTRACT_SHA256,
        "data_manifest_sha256": sha256_file(root / "manifest.json"), "parameters_optimized": False,
        "data_quality": data_quality,
        "scenarios": {"baseline": baseline, "adverse": adverse, "zero_funding": zero, "funding_inverted": inverted, "delayed_adverse_7d": delayed, "spot_only_benchmark": benchmark},
        "floors": floors, "verdict": "DEVELOPMENT_PASS" if all(floors.values()) else "DEVELOPMENT_FAIL",
        "selection_2026_acquired": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"output exists: {args.output}")
    result = evaluate(args.data_root)
    result["engine_sha256"] = sha256_file(Path(__file__))
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "output": str(args.output), "output_sha256": sha256_file(args.output), "verdict": result["verdict"],
        "floors": result["floors"], "scenarios": {name: {key: value for key, value in scenario.items() if key in {
            "net_pnl_usd", "annualized_return", "daily_sharpe", "profit_factor", "maximum_drawdown_fraction",
            "chronological_half_pnl_usd", "positive_years", "positive_quarters", "completed_episodes",
            "funding_pnl_usd", "spot_pnl_usd", "future_price_pnl_usd", "scalable_capital_usd",
            "minimum_maintenance_buffer",
        }} for name, scenario in result["scenarios"].items()},
    }, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
