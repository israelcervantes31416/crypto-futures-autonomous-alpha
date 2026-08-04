"""Frozen DEVELOPMENT replay for Lineage-012 slow cross-sectional reversal."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np


DAY_MS = 86_400_000
CAPITAL = 100_000.0
CACHE_SHA256 = "f4df986f0cbe971fe957f884f96631af7330c5b266361fb995d1f6357e127e22"
CONTRACT_SHA256 = "b3290e7e7d4271f0ee528e4be0ca6717b55e55cd9136421df9be482e64b432c6"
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
        raise ValueError("B24 TRAIN cache checksum mismatch")
    with np.load(path, allow_pickle=False) as source:
        data = {key: source[key] for key in source.files}
    required = {
        "day_ms", "symbols", "membership", "execution_open", "close",
        "quote_volume", "funding_cash_full_per_unit",
        "funding_cash_after_entry_per_unit", "funding_cash_before_exit_per_unit",
    }
    if not required.issubset(data):
        raise ValueError("unexpected B24 TRAIN cache schema")
    days = data["day_ms"].astype(np.int64)
    if days[0] > int(np.datetime64("2020-01-01", "ms").astype(np.int64)):
        raise ValueError("missing frozen warmup")
    if days[-1] != END_MS or np.any(np.diff(days) != DAY_MS):
        raise ValueError("unexpected DEVELOPMENT day boundary")
    data["day_ms"] = days
    return data


def _monday(day_ms: int) -> bool:
    # 1970-01-01 was Thursday; Monday is zero.
    return ((day_ms // DAY_MS) + 3) % 7 == 0


def cohort_weights(
    data: dict[str, np.ndarray],
    index: int,
    committed_weights: np.ndarray,
    *,
    signal_delay_days: int = 0,
    invert: bool = False,
) -> tuple[np.ndarray, dict[str, object]]:
    symbols = data["symbols"]
    signal_end = index - 8 - signal_delay_days
    signal_start = signal_end - 56
    vol_start = index - 57
    history_start = index - 120
    volume_start = index - 28
    if min(signal_start, vol_start, history_start, volume_start) < 0:
        return np.zeros(symbols.size), {"eligible": 0, "selected": 0}
    close = data["close"]
    volume = data["quote_volume"]
    current_open = data["execution_open"][index]
    eligible: list[tuple[int, float, float]] = []
    for column in range(symbols.size):
        history = close[history_start:index, column]
        signal_prices = close[[signal_start, signal_end], column]
        vol_prices = close[vol_start:index, column]
        prior_volume = volume[volume_start:index, column]
        if (
            not bool(data["membership"][index, column])
            or np.count_nonzero(np.isfinite(history)) < 120
            or not np.all(np.isfinite(signal_prices))
            or signal_prices[0] <= 0
            or not np.all(np.isfinite(vol_prices))
            or np.any(vol_prices <= 0)
            or not np.isfinite(current_open[column])
            or current_open[column] <= 0
            or np.count_nonzero(np.isfinite(prior_volume)) < 28
            or float(np.median(prior_volume)) < 10_000_000.0
        ):
            continue
        relative_return = float(signal_prices[1] / signal_prices[0] - 1.0)
        volatility = float(np.std(np.diff(np.log(vol_prices)), ddof=1))
        if np.isfinite(volatility) and volatility > 0:
            eligible.append((column, relative_return, volatility))
    if len(eligible) < 8:
        return np.zeros(symbols.size), {"eligible": len(eligible), "selected": 0}

    # Stable symbol identity resolves exact ties without looking at outcomes.
    eligible.sort(key=lambda row: (-row[2], str(symbols[row[0]])))
    volatile = eligible[: math.ceil(len(eligible) * 0.5)]
    volatile.sort(key=lambda row: (row[1], str(symbols[row[0]])))
    count = max(2, math.floor(len(volatile) * 0.25))
    losers = volatile[:count]
    winners = volatile[-count:]
    raw = np.zeros(symbols.size, dtype=np.float64)
    side_weight = 0.125 / 2.0 / count
    for column, _, _ in losers:
        raw[column] = -side_weight if invert else side_weight
    for column, _, _ in winners:
        raw[column] = side_weight if invert else -side_weight

    # Existing cohorts keep fixed quantities.  A new cohort receives only the
    # unused frozen 10% allocation headroom, then its two sides are scaled down
    # to the smaller gross so no leverage is introduced.
    proposed_total = np.clip(committed_weights + raw, -0.10, 0.10)
    weights = proposed_total - committed_weights
    long_gross = float(weights[weights > 0].sum())
    short_gross = float(-weights[weights < 0].sum())
    common = min(long_gross, short_gross)
    if common <= 0:
        weights[:] = 0.0
    else:
        if long_gross > common:
            weights[weights > 0] *= common / long_gross
        if short_gross > common:
            weights[weights < 0] *= common / short_gross
    return weights, {
        "eligible": len(eligible),
        "high_volatility_universe": len(volatile),
        "symbols_per_side": count,
        "selected": int(np.count_nonzero(weights)),
    }


@dataclass
class Cohort:
    exit_index: int
    weights: np.ndarray
    quantity: np.ndarray


def replay(
    data: dict[str, np.ndarray],
    *,
    cost_bps: float,
    signal_delay_days: int = 0,
    invert: bool = False,
    zero_funding: bool = False,
) -> dict[str, object]:
    days = data["day_ms"]
    symbols = data["symbols"]
    start = int(np.searchsorted(days, START_MS))
    end = int(np.searchsorted(days, END_MS))
    if int(days[start]) != START_MS or int(days[end]) != END_MS:
        raise ValueError("frozen scoring boundary missing")
    active: list[Cohort] = []
    quantity = np.zeros(symbols.size, dtype=np.float64)
    committed_weights = np.zeros(symbols.size, dtype=np.float64)
    daily_rows: list[dict[str, object]] = []
    components = {
        "price": np.zeros(symbols.size),
        "funding": np.zeros(symbols.size),
        "cost": np.zeros(symbols.size),
    }
    nonzero_allocations = 0
    maximum_participation = 0.0
    capacity_breaches = 0
    maximum_target_gross = 0.0
    maximum_target_absolute_net = 0.0
    all_data_valid = True

    for index in range(start, end + 1):
        day = int(days[index])
        old_quantity = quantity.copy()
        open_now = data["execution_open"][index]
        event = "hold"
        cohort_diagnostic: dict[str, object] = {}
        if index == end:
            active = []
            quantity = np.zeros_like(quantity)
            committed_weights = np.zeros_like(committed_weights)
            event = "final_flatten"
        elif _monday(day):
            active = [cohort for cohort in active if cohort.exit_index > index]
            committed_weights = sum(
                (cohort.weights for cohort in active), start=np.zeros(symbols.size)
            )
            weights, cohort_diagnostic = cohort_weights(
                data, index, committed_weights,
                signal_delay_days=signal_delay_days, invert=invert,
            )
            if np.any(weights):
                if not np.all(np.isfinite(open_now[weights != 0])):
                    raise ValueError("missing execution open for new cohort")
                cohort = Cohort(
                    exit_index=index + 56,
                    weights=weights,
                    quantity=np.divide(
                        weights * CAPITAL,
                        open_now,
                        out=np.zeros_like(weights),
                        where=np.isfinite(open_now) & (open_now > 0),
                    ),
                )
                active.append(cohort)
                nonzero_allocations += int(np.count_nonzero(weights))
            committed_weights = sum(
                (cohort.weights for cohort in active), start=np.zeros(symbols.size)
            )
            quantity = sum(
                (cohort.quantity for cohort in active), start=np.zeros(symbols.size)
            )
            event = "rebalance"

        delta = quantity - old_quantity
        live_or_fill = (quantity != 0) | (old_quantity != 0) | (delta != 0)
        if np.any(live_or_fill & (~np.isfinite(open_now) | (open_now <= 0))):
            all_data_valid = False
            raise ValueError(f"missing live execution price at day index {index}")
        delta_notional = np.abs(delta) * np.where(np.isfinite(open_now), open_now, 0.0)
        cost_by_symbol = delta_notional * cost_bps / 10_000.0
        if np.any(delta != 0):
            prior = data["quote_volume"][index - 28:index]
            median_volume = np.full(symbols.size, np.nan)
            for column in np.flatnonzero(delta != 0):
                finite = prior[:, column][np.isfinite(prior[:, column])]
                if finite.size:
                    median_volume[column] = float(np.median(finite))
            participation = np.divide(
                delta_notional, median_volume,
                out=np.full(symbols.size, np.inf),
                where=np.isfinite(median_volume) & (median_volume > 0),
            )
            traded = delta != 0
            maximum_participation = max(maximum_participation, float(np.max(participation[traded])))
            capacity_breaches += int(np.count_nonzero(traded & (participation > 0.0025)))

        before = data["funding_cash_before_exit_per_unit"][index]
        after = data["funding_cash_after_entry_per_unit"][index]
        if np.any((old_quantity != 0) & ~np.isfinite(before)) or np.any((quantity != 0) & ~np.isfinite(after)):
            all_data_valid = False
            raise ValueError(f"missing live funding at day index {index}")
        funding_by_symbol = np.zeros(symbols.size)
        if not zero_funding:
            funding_by_symbol = (
                old_quantity * np.nan_to_num(before, nan=0.0)
                + quantity * np.nan_to_num(after, nan=0.0)
            )
        price_by_symbol = np.zeros(symbols.size)
        if index < end:
            open_next = data["execution_open"][index + 1]
            missing_next = (quantity != 0) & (~np.isfinite(open_next) | (open_next <= 0))
            if np.any(missing_next):
                all_data_valid = False
                missing_symbols = [str(value) for value in symbols[missing_next]]
                day_text = str(np.datetime64(day, "ms"))
                raise ValueError(
                    f"missing next execution price after {day_text}: {missing_symbols}"
                )
            price_by_symbol = quantity * (
                np.nan_to_num(open_next, nan=0.0) - np.nan_to_num(open_now, nan=0.0)
            )
        net_by_symbol = price_by_symbol + funding_by_symbol - cost_by_symbol
        for name, values in (
            ("price", price_by_symbol), ("funding", funding_by_symbol), ("cost", cost_by_symbol)
        ):
            components[name] += values
        marked_notional = quantity * np.nan_to_num(open_now, nan=0.0)
        target_gross = float(np.abs(committed_weights).sum())
        target_net = float(committed_weights.sum())
        maximum_target_gross = max(maximum_target_gross, target_gross)
        maximum_target_absolute_net = max(maximum_target_absolute_net, abs(target_net))
        daily_rows.append({
            "day_ms": day,
            "event": event,
            "price_pnl_usd": float(price_by_symbol.sum()),
            "funding_pnl_usd": float(funding_by_symbol.sum()),
            "cost_usd": float(cost_by_symbol.sum()),
            "net_pnl_usd": float(net_by_symbol.sum()),
            "turnover_usd": float(delta_notional.sum()),
            "target_gross": target_gross,
            "target_net": target_net,
            "marked_gross": float(np.abs(marked_notional).sum() / CAPITAL),
            "marked_net": float(marked_notional.sum() / CAPITAL),
            **cohort_diagnostic,
        })

    daily = np.asarray([float(row["net_pnl_usd"]) for row in daily_rows])
    total = float(daily.sum())
    equity = CAPITAL + np.cumsum(daily)
    peaks = np.maximum.accumulate(np.concatenate(([CAPITAL], equity)))
    drawdown = (peaks[1:] - equity) / peaks[1:]
    std = float(np.std(daily / CAPITAL, ddof=1))
    gross_profit = float(daily[daily > 0].sum())
    gross_loss = float(-daily[daily < 0].sum())
    day_values = np.asarray([int(row["day_ms"]) for row in daily_rows], dtype=np.int64)
    years = day_values.astype("datetime64[ms]").astype("datetime64[Y]").astype(str)
    months = day_values.astype("datetime64[ms]").astype("datetime64[M]").astype(str)
    quarters = np.asarray([f"{value[:4]}Q{(int(value[5:7]) - 1) // 3 + 1}" for value in months])
    year_pnl = {year: float(daily[years == year].sum()) for year in sorted(set(years))}
    quarter_pnl = {quarter: float(daily[quarters == quarter].sum()) for quarter in sorted(set(quarters))}
    symbol_net = components["price"] + components["funding"] - components["cost"]
    symbol_pnl = {str(symbol): float(symbol_net[column]) for column, symbol in enumerate(symbols)}
    positive_symbol = symbol_net[symbol_net > 0]
    split = int(np.searchsorted(day_values, int(np.datetime64("2023-01-01", "ms").astype(np.int64))))
    return {
        "cost_bps": cost_bps,
        "signal_delay_days": signal_delay_days,
        "invert": invert,
        "zero_funding": zero_funding,
        "net_pnl_usd": total,
        "annualized_return": total / CAPITAL / 4.0,
        "daily_sharpe": float(np.mean(daily / CAPITAL) / std * np.sqrt(365.25)) if std > 0 else 0.0,
        "profit_factor": gross_profit / gross_loss if gross_loss > 0 else 999.0,
        "maximum_drawdown_fraction": float(np.max(drawdown)) if drawdown.size else 0.0,
        "chronological_half_pnl_usd": [float(daily[:split].sum()), float(daily[split:].sum())],
        "year_pnl_usd": year_pnl,
        "quarter_pnl_usd": quarter_pnl,
        "positive_years": sum(value > 0 for value in year_pnl.values()),
        "positive_quarters": sum(value > 0 for value in quarter_pnl.values()),
        "leave_best_year_pnl_usd": total - max(year_pnl.values()),
        "leave_best_symbol_pnl_usd": total - max(symbol_pnl.values()),
        "maximum_positive_symbol_pnl_share": (
            float(np.max(positive_symbol) / np.sum(positive_symbol)) if positive_symbol.size else 1.0
        ),
        "nonzero_cohort_allocations": nonzero_allocations,
        "price_pnl_usd": float(components["price"].sum()),
        "funding_pnl_usd": float(components["funding"].sum()),
        "cost_usd": float(components["cost"].sum()),
        "symbol_pnl_usd": symbol_pnl,
        "maximum_participation": maximum_participation,
        "capacity_breaches": capacity_breaches,
        "scalable_capital_usd": (
            CAPITAL * 0.0025 / maximum_participation if maximum_participation > 0 else 0.0
        ),
        "maximum_target_gross": maximum_target_gross,
        "maximum_target_absolute_net": maximum_target_absolute_net,
        "all_data_valid": all_data_valid,
        "ledger_reconciliation_error_usd": float(
            total - (components["price"].sum() + components["funding"].sum() - components["cost"].sum())
        ),
        "daily": daily_rows,
    }


def evaluate(cache: dict[str, np.ndarray]) -> dict[str, object]:
    baseline = replay(cache, cost_bps=10.0)
    adverse = replay(cache, cost_bps=20.0)
    zero_funding = replay(cache, cost_bps=10.0, zero_funding=True)
    inverted = replay(cache, cost_bps=0.0, invert=True)
    delayed = replay(cache, cost_bps=20.0, signal_delay_days=7)
    floors = {
        "baseline_and_adverse_net_positive": baseline["net_pnl_usd"] > 0 and adverse["net_pnl_usd"] > 0,
        "baseline_annualized_return_at_least_8pct": baseline["annualized_return"] >= 0.08,
        "adverse_annualized_return_at_least_5pct": adverse["annualized_return"] >= 0.05,
        "baseline_sharpe_at_least_0_80": baseline["daily_sharpe"] >= 0.80,
        "baseline_profit_factor_at_least_1_10": baseline["profit_factor"] >= 1.10,
        "maximum_drawdown_at_most_15pct": max(baseline["maximum_drawdown_fraction"], adverse["maximum_drawdown_fraction"]) <= 0.15,
        "both_chronological_halves_positive": all(value > 0 for value in baseline["chronological_half_pnl_usd"]),
        "at_least_3_positive_years": baseline["positive_years"] >= 3,
        "at_least_10_positive_quarters": baseline["positive_quarters"] >= 10,
        "leave_best_year_positive": baseline["leave_best_year_pnl_usd"] > 0,
        "leave_best_symbol_positive": baseline["leave_best_symbol_pnl_usd"] > 0,
        "maximum_positive_symbol_share_at_most_35pct": baseline["maximum_positive_symbol_pnl_share"] <= 0.35,
        "at_least_500_nonzero_cohort_allocations": baseline["nonzero_cohort_allocations"] >= 500,
        "zero_funding_retains_at_least_80pct": baseline["net_pnl_usd"] > 0 and zero_funding["net_pnl_usd"] >= 0.8 * baseline["net_pnl_usd"],
        "inverted_signal_loses_before_costs": inverted["net_pnl_usd"] < 0,
        "delayed_adverse_both_halves_positive": all(value > 0 for value in delayed["chronological_half_pnl_usd"]),
        "capacity_and_scalable_capital_pass": baseline["capacity_breaches"] == 0 and baseline["scalable_capital_usd"] >= 500_000.0,
        "target_gross_and_net_pass": baseline["maximum_target_gross"] <= 1.0 + 1e-12 and baseline["maximum_target_absolute_net"] <= 0.01 + 1e-12,
        "data_and_ledger_valid": baseline["all_data_valid"] and adverse["all_data_valid"] and abs(baseline["ledger_reconciliation_error_usd"]) < 0.01,
    }
    compact_scenarios: dict[str, dict[str, object]] = {}
    for name, scenario in (
        ("baseline", baseline), ("adverse", adverse), ("zero_funding", zero_funding),
        ("inverted_zero_cost", inverted), ("adverse_signal_delayed_7d", delayed),
    ):
        compact_scenarios[name] = {key: value for key, value in scenario.items() if key != "daily"}
    return {
        "schema_version": "1.0",
        "candidate_id": "L012-USD-M-XS-REVERSAL-56D-SKIP7-COHORT8",
        "phase": "DEVELOPMENT",
        "contract_sha256": CONTRACT_SHA256,
        "cache_sha256": CACHE_SHA256,
        "parameters_optimized": False,
        "scenarios": compact_scenarios,
        "floors": floors,
        "verdict": "DEVELOPMENT_PASS" if all(floors.values()) else "DEVELOPMENT_FAIL",
        "selection_2026_acquired": False,
        "test_confirmation_opened": False,
        "baseline_daily_ledger": baseline["daily"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=Path("data/derived/b24/train_daily.npz"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"output already exists: {args.output}")
    data = load_cache(args.cache)
    try:
        result = evaluate(data)
    except ValueError as exc:
        result = {
            "schema_version": "1.0",
            "candidate_id": "L012-USD-M-XS-REVERSAL-56D-SKIP7-COHORT8",
            "phase": "DEVELOPMENT",
            "contract_sha256": CONTRACT_SHA256,
            "cache_sha256": CACHE_SHA256,
            "parameters_optimized": False,
            "verdict": "DEVELOPMENT_FAIL_CLOSED_DATA_INVALID",
            "failure": str(exc),
            "floor_evaluation_aborted": True,
            "floors": {"all_live_observations_valid": False},
            "selection_2026_acquired": False,
            "test_confirmation_opened": False,
        }
    result["engine_sha256"] = sha256_file(Path(__file__))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps({
        "output": str(args.output),
        "output_sha256": sha256_file(args.output),
        "verdict": result["verdict"],
        "floors": result["floors"],
        "scenarios": {
            name: {key: value for key, value in scenario.items() if key in {
                "net_pnl_usd", "annualized_return", "daily_sharpe", "profit_factor",
                "maximum_drawdown_fraction", "positive_years", "positive_quarters",
                "chronological_half_pnl_usd", "maximum_participation", "scalable_capital_usd",
            }} for name, scenario in result.get("scenarios", {}).items()
        },
        "failure": result.get("failure"),
    }, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
