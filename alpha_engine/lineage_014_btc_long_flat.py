"""Frozen BTCUSDT long/flat 50/200-day trend replay for Lineage-014."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


DAY_MS = 86_400_000
CAPITAL = 100_000.0
NOTIONAL = 50_000.0
CACHE_SHA256 = "f4df986f0cbe971fe957f884f96631af7330c5b266361fb995d1f6357e127e22"
CONTRACT_SHA256 = "316f9561e59ed86c30c2ed8662bdfa66b145489179fbdeb4c98991e6e96d7138"
START_MS = int(np.datetime64("2021-01-04", "ms").astype(np.int64))
END_MS = int(np.datetime64("2024-12-31", "ms").astype(np.int64))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_cache(path: Path) -> dict[str, np.ndarray]:
    if sha256_file(path) != CACHE_SHA256:
        raise ValueError("B24 TRAIN checksum mismatch")
    with np.load(path, allow_pickle=False) as source:
        data = {key: source[key] for key in source.files}
    required = {
        "day_ms", "symbols", "execution_open", "high", "low", "close", "quote_volume",
        "funding_cash_after_entry_per_unit", "funding_cash_before_exit_per_unit",
    }
    if not required.issubset(data) or list(data["symbols"]).count("BTCUSDT") != 1:
        raise ValueError("unexpected DEVELOPMENT cache schema")
    if int(data["day_ms"][-1]) != END_MS or np.any(np.diff(data["day_ms"]) != DAY_MS):
        raise ValueError("unexpected DEVELOPMENT boundary")
    return data


def _monday(day_ms: int) -> bool:
    return ((day_ms // DAY_MS) + 3) % 7 == 0


def trend_signal(close: np.ndarray, signal_index: int) -> bool:
    if signal_index < 199:
        return False
    slow = close[signal_index - 199 : signal_index + 1]
    fast = close[signal_index - 49 : signal_index + 1]
    if not np.all(np.isfinite(slow)) or np.any(slow <= 0):
        raise ValueError("missing causal trend history")
    return bool(close[signal_index] > np.mean(slow) and np.mean(fast) > np.mean(slow))


def replay(
    data: dict[str, np.ndarray],
    *,
    cost_bps: float,
    signal_delay_days: int = 0,
    invert: bool = False,
    zero_funding: bool = False,
    always_long: bool = False,
) -> dict[str, object]:
    column = int(np.flatnonzero(data["symbols"] == "BTCUSDT")[0])
    days = data["day_ms"].astype(np.int64)
    start = int(np.searchsorted(days, START_MS))
    end = int(np.searchsorted(days, END_MS))
    close = data["close"][:, column]
    opens = data["execution_open"][:, column]
    quantity = 0.0
    daily: list[float] = []
    price_component = 0.0
    funding_component = 0.0
    cost_component = 0.0
    cumulative = 0.0
    episodes: list[float] = []
    episode_pnl: float | None = None
    maximum_participation = 0.0
    capacity_breaches = 0
    minimum_buffer = np.inf

    for index in range(start, end + 1):
        day = int(days[index])
        old_quantity = quantity
        if not np.isfinite(opens[index]) or opens[index] <= 0:
            raise ValueError(f"missing BTC execution open at {day}")
        desired_sign = int(np.sign(quantity))
        if index == end:
            desired_sign = 0
        elif always_long:
            desired_sign = 1
        elif _monday(day):
            signal_index = index - 1 - signal_delay_days
            is_long = trend_signal(close, signal_index)
            desired_sign = (-1 if invert else 1) if is_long else 0
        if desired_sign != int(np.sign(quantity)):
            new_quantity = desired_sign * NOTIONAL / opens[index] if desired_sign else 0.0
        else:
            new_quantity = quantity
        delta = new_quantity - old_quantity
        delta_notional = abs(delta) * opens[index]
        cost = delta_notional * cost_bps / 10_000.0
        if delta_notional > 0:
            prior = data["quote_volume"][index - 28 : index, column]
            if prior.size != 28 or not np.all(np.isfinite(prior)) or np.any(prior <= 0):
                raise ValueError("missing prior capacity window")
            participation = delta_notional / float(np.median(prior))
            maximum_participation = max(maximum_participation, participation)
            capacity_breaches += int(participation > 0.0025)
        before = data["funding_cash_before_exit_per_unit"][index, column]
        after = data["funding_cash_after_entry_per_unit"][index, column]
        if (old_quantity != 0 and not np.isfinite(before)) or (new_quantity != 0 and not np.isfinite(after)):
            raise ValueError("missing live funding cashflow")
        funding = 0.0 if zero_funding else old_quantity * np.nan_to_num(before) + new_quantity * np.nan_to_num(after)
        price = 0.0
        if index < end:
            if not np.isfinite(opens[index + 1]) or opens[index + 1] <= 0:
                raise ValueError("missing next BTC execution open")
            price = new_quantity * (opens[index + 1] - opens[index])
        pnl = price + funding - cost

        if old_quantity != 0 and desired_sign == 0:
            assert episode_pnl is not None
            episode_pnl += funding - cost
            episodes.append(episode_pnl)
            episode_pnl = None
        elif old_quantity == 0 and desired_sign != 0:
            episode_pnl = price + funding - cost
        elif new_quantity != 0:
            assert episode_pnl is not None
            episode_pnl += price + funding - cost

        price_component += price
        funding_component += funding
        cost_component += cost
        cumulative += pnl
        daily.append(pnl)
        quantity = new_quantity

        if quantity != 0:
            worst = data["low" if quantity > 0 else "high"][index, column]
            if not np.isfinite(worst) or worst <= 0:
                raise ValueError("missing live conservative risk mark")
            equity_at_worst = CAPITAL + cumulative + quantity * (worst - opens[min(index + 1, end)])
            maintenance = abs(quantity) * worst * 0.05
            minimum_buffer = min(minimum_buffer, equity_at_worst / maintenance)

    if quantity != 0 or episode_pnl is not None:
        raise ValueError("final flatten reconciliation failed")
    values = np.asarray(daily)
    equity = CAPITAL + np.cumsum(values)
    peaks = np.maximum.accumulate(np.concatenate(([CAPITAL], equity)))
    drawdown = (peaks[1:] - equity) / peaks[1:]
    std = float(np.std(values / CAPITAL, ddof=1))
    score_days = days[start : end + 1]
    years = score_days.astype("datetime64[ms]").astype("datetime64[Y]").astype(str)
    months = score_days.astype("datetime64[ms]").astype("datetime64[M]").astype(str)
    quarters = np.asarray([f"{month[:4]}Q{(int(month[5:7]) - 1) // 3 + 1}" for month in months])
    year_pnl = {year: float(values[years == year].sum()) for year in sorted(set(years))}
    quarter_pnl = {quarter: float(values[quarters == quarter].sum()) for quarter in sorted(set(quarters))}
    split = int(np.searchsorted(score_days, int(np.datetime64("2023-01-01", "ms").astype(np.int64))))
    total = float(values.sum())
    return {
        "net_pnl_usd": total,
        "annualized_return": total / CAPITAL / 4.0,
        "daily_sharpe": float(np.mean(values / CAPITAL) / std * np.sqrt(365.25)) if std > 0 else 0.0,
        "profit_factor": float(values[values > 0].sum() / -values[values < 0].sum()) if np.any(values < 0) else 999.0,
        "maximum_drawdown_fraction": float(np.max(drawdown)),
        "chronological_half_pnl_usd": [float(values[:split].sum()), float(values[split:].sum())],
        "year_pnl_usd": year_pnl,
        "quarter_pnl_usd": quarter_pnl,
        "positive_years": sum(value > 0 for value in year_pnl.values()),
        "positive_quarters": sum(value > 0 for value in quarter_pnl.values()),
        "leave_best_year_pnl_usd": total - max(year_pnl.values()),
        "completed_episodes": len(episodes),
        "leave_best_episode_pnl_usd": total - max(episodes) if episodes else -np.inf,
        "price_pnl_usd": price_component,
        "funding_pnl_usd": funding_component,
        "cost_usd": cost_component,
        "maximum_participation": maximum_participation,
        "capacity_breaches": capacity_breaches,
        "scalable_capital_usd": CAPITAL * 0.0025 / maximum_participation if maximum_participation > 0 else 0.0,
        "minimum_maintenance_buffer": float(minimum_buffer) if np.isfinite(minimum_buffer) else 0.0,
        "ledger_reconciliation_error_usd": total - (price_component + funding_component - cost_component),
    }


def evaluate(data: dict[str, np.ndarray]) -> dict[str, object]:
    baseline = replay(data, cost_bps=10.0)
    adverse = replay(data, cost_bps=20.0)
    zero = replay(data, cost_bps=10.0, zero_funding=True)
    inverted = replay(data, cost_bps=0.0, invert=True)
    delayed = replay(data, cost_bps=20.0, signal_delay_days=7)
    benchmark = replay(data, cost_bps=10.0, always_long=True)
    floors = {
        "baseline_and_adverse_positive": baseline["net_pnl_usd"] > 0 and adverse["net_pnl_usd"] > 0,
        "baseline_annualized_at_least_6pct": baseline["annualized_return"] >= 0.06,
        "adverse_annualized_at_least_4pct": adverse["annualized_return"] >= 0.04,
        "baseline_sharpe_at_least_0_8": baseline["daily_sharpe"] >= 0.8,
        "baseline_profit_factor_at_least_1_15": baseline["profit_factor"] >= 1.15,
        "maximum_drawdown_at_most_12pct": baseline["maximum_drawdown_fraction"] <= 0.12,
        "both_halves_positive": all(value > 0 for value in baseline["chronological_half_pnl_usd"]),
        "at_least_3_positive_years": baseline["positive_years"] >= 3,
        "at_least_9_positive_quarters": baseline["positive_quarters"] >= 9,
        "leave_best_year_and_3_episodes": baseline["leave_best_year_pnl_usd"] > 0 and baseline["completed_episodes"] >= 3,
        "zero_funding_positive": zero["net_pnl_usd"] > 0,
        "short_flat_inversion_loses": inverted["net_pnl_usd"] < 0,
        "delayed_adverse_both_halves_positive": all(value > 0 for value in delayed["chronological_half_pnl_usd"]),
        "benchmark_improvement": baseline["daily_sharpe"] >= benchmark["daily_sharpe"] + 0.30 and baseline["maximum_drawdown_fraction"] <= 0.60 * benchmark["maximum_drawdown_fraction"],
        "capacity_and_5m_scalability": baseline["capacity_breaches"] == 0 and baseline["scalable_capital_usd"] >= 5_000_000.0,
        "adverse_margin_buffer_at_least_10": adverse["minimum_maintenance_buffer"] >= 10.0,
        "ledger_reconciles": abs(baseline["ledger_reconciliation_error_usd"]) < 0.01,
    }
    floors = {name: bool(value) for name, value in floors.items()}
    return {
        "schema_version": "1.0", "candidate_id": "L014-BTCUSDT-LONG-FLAT-SMA50-200-WEEKLY-50PCT",
        "phase": "DEVELOPMENT", "contract_sha256": CONTRACT_SHA256,
        "cache_sha256": CACHE_SHA256, "parameters_optimized": False,
        "scenarios": {"baseline": baseline, "adverse": adverse, "zero_funding": zero, "short_flat_zero_cost": inverted, "delayed_adverse_7d": delayed, "always_long_benchmark": benchmark},
        "floors": floors, "verdict": "DEVELOPMENT_PASS" if all(floors.values()) else "DEVELOPMENT_FAIL",
        "selection_2026_acquired": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=Path("data/derived/b24/train_daily.npz"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"output exists: {args.output}")
    result = evaluate(load_cache(args.cache))
    result["engine_sha256"] = sha256_file(Path(__file__))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "output": str(args.output), "output_sha256": sha256_file(args.output), "verdict": result["verdict"],
        "floors": result["floors"], "scenarios": {name: {key: value for key, value in scenario.items() if key in {
            "net_pnl_usd", "annualized_return", "daily_sharpe", "profit_factor", "maximum_drawdown_fraction",
            "chronological_half_pnl_usd", "positive_years", "positive_quarters", "completed_episodes",
            "funding_pnl_usd", "scalable_capital_usd", "minimum_maintenance_buffer",
        }} for name, scenario in result["scenarios"].items()},
    }, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
