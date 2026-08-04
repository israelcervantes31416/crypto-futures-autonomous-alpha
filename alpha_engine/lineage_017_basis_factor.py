"""Frozen Bybit DEVELOPMENT replay for Lineage-017 basis factor."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np


DAY_MS = 86_400_000
CAPITAL = 100_000.0
START_MS = int(np.datetime64("2022-01-01", "ms").astype(np.int64))
END_MS = int(np.datetime64("2025-12-07", "ms").astype(np.int64))
KLINE_MANIFEST_SHA256 = "7cc536b76ad324133ba3d018d3678ad5b7296e17ef5847ac0018b49fbc65bb48"
FUNDING_MANIFEST_SHA256 = "5164b7b02a07c1e57a1ce81e7ce876e77460d6863c95a1c1b9482b89922435bb"
CONTRACT_SHA256 = "3de7ada8b8b15198930525ff4e3511006e3ff4e78ef96c7a93f4cb556c1041d6"
SYMBOLS = (
    "ADAUSDT", "BCHUSDT", "BNBUSDT", "BTCUSDT", "DOGEUSDT",
    "ETHUSDT", "LINKUSDT", "LTCUSDT", "SOLUSDT", "XRPUSDT",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _verified_manifest(root: Path, expected_sha: str) -> dict[str, object]:
    path = root / "manifest.json"
    if sha256_file(path) != expected_sha:
        raise ValueError(f"manifest checksum mismatch: {root.name}")
    return json.loads(path.read_text(encoding="utf-8"))


def _verified_npz(root: Path, row: dict[str, object]) -> dict[str, np.ndarray]:
    path = root / str(row["relative_path"])
    if sha256_file(path) != row["sha256"]:
        raise ValueError(f"artifact checksum mismatch: {path.name}")
    with np.load(path, allow_pickle=False) as source:
        return {key: source[key] for key in source.files}


def load_panel(kline_root: Path, funding_root: Path) -> dict[str, np.ndarray]:
    kline_manifest = _verified_manifest(kline_root, KLINE_MANIFEST_SHA256)
    funding_manifest = _verified_manifest(funding_root, FUNDING_MANIFEST_SHA256)
    if kline_manifest.get("sealed_holdout_acquired") or funding_manifest.get("sealed_holdout_acquired"):
        raise ValueError("unexpected sealed holdout flag")
    kline_rows = {
        (str(row["category"]), str(row["symbol"])): row
        for row in kline_manifest["artifacts"]
    }
    funding_rows = {str(row["symbol"]): row for row in funding_manifest["artifacts"]}
    days = np.arange(START_MS - 29 * DAY_MS, END_MS + DAY_MS, DAY_MS, dtype=np.int64)
    shape = (days.size, len(SYMBOLS))
    fields = {
        name: np.full(shape, np.nan)
        for name in ("future_open", "future_high", "future_low", "future_close", "future_turnover", "spot_close")
    }
    funding_rate = np.full(shape, np.nan)
    funding_events = np.zeros(shape, dtype=np.int64)

    for column, symbol in enumerate(SYMBOLS):
        for category in ("linear", "spot"):
            row = kline_rows.get((category, symbol))
            if row is None:
                raise ValueError(f"missing allowlisted kline: {category}/{symbol}")
            source = _verified_npz(kline_root, row)
            times = source["open_time_ms"].astype(np.int64)
            positions = np.searchsorted(times, days)
            present = positions < times.size
            present[present] &= times[positions[present]] == days[present]
            if category == "spot":
                fields["spot_close"][present, column] = source["close"][positions[present]]
            else:
                for source_name, target_name in (
                    ("open", "future_open"), ("high", "future_high"),
                    ("low", "future_low"), ("close", "future_close"),
                    ("turnover", "future_turnover"),
                ):
                    fields[target_name][present, column] = source[source_name][positions[present]]
        funding_row = funding_rows.get(symbol)
        if funding_row is None:
            raise ValueError(f"missing allowlisted funding: {symbol}")
        source = _verified_npz(funding_root, funding_row)
        timestamps = source["timestamp_ms"].astype(np.int64)
        rates = source["funding_rate"].astype(np.float64)
        for day_index, day_value in enumerate(days[:-1]):
            day = int(day_value)
            left = int(np.searchsorted(timestamps, day, side="right"))
            right = int(np.searchsorted(timestamps, day + DAY_MS, side="left"))
            if right > left:
                funding_rate[day_index, column] = float(rates[left:right].sum())
                funding_events[day_index, column] = right - left
    return {
        "day_ms": days, "symbols": np.asarray(SYMBOLS),
        **fields, "funding_rate_inside_interval": funding_rate,
        "funding_events_inside_interval": funding_events,
    }


def basis_weights(
    panel: dict[str, np.ndarray], index: int, *, signal_delay_days: int = 0,
    invert: bool = False,
) -> tuple[np.ndarray, int]:
    signal_index = index - 1 - signal_delay_days
    if signal_index < 0:
        return np.zeros(len(SYMBOLS)), 0
    spot = panel["spot_close"][signal_index]
    future = panel["future_close"][signal_index]
    current_open = panel["future_open"][index]
    high = panel["future_high"][index]
    low = panel["future_low"][index]
    prior_turnover = panel["future_turnover"][index - 28:index]
    eligible = (
        np.isfinite(spot) & (spot > 0) & np.isfinite(future) & (future > 0)
        & np.isfinite(current_open) & (current_open > 0)
        & np.isfinite(high) & np.isfinite(low)
        & np.all(np.isfinite(prior_turnover) & (prior_turnover > 0), axis=0)
    )
    columns = np.flatnonzero(eligible)
    if columns.size < 6:
        return np.zeros(len(SYMBOLS)), int(columns.size)
    basis = (spot[columns] - future[columns]) / future[columns]
    ranked = sorted(columns.tolist(), key=lambda column: (float(basis[np.flatnonzero(columns == column)[0]]), SYMBOLS[column]))
    count = max(2, math.floor(len(ranked) / 3))
    low_columns = ranked[:count]
    high_columns = ranked[-count:]
    if invert:
        low_columns, high_columns = high_columns, low_columns
    weights = np.zeros(len(SYMBOLS))
    weights[high_columns] = 0.5 / count
    weights[low_columns] = -0.5 / count
    return weights, int(columns.size)


def replay(
    panel: dict[str, np.ndarray], *, cost_bps: float, signal_delay_days: int = 0,
    invert: bool = False, zero_funding: bool = False,
) -> dict[str, object]:
    days = panel["day_ms"]
    start = int(np.searchsorted(days, START_MS))
    end = int(np.searchsorted(days, END_MS))
    if int(days[start]) != START_MS or int(days[end]) != END_MS:
        raise ValueError("scoring boundary missing")
    quantity = np.zeros(len(SYMBOLS))
    cumulative = 0.0
    components = {name: np.zeros(len(SYMBOLS)) for name in ("price", "funding", "cost")}
    daily_rows: list[dict[str, object]] = []
    maximum_participation = 0.0
    capacity_breaches = 0
    minimum_margin_buffer = float("inf")
    maximum_target_gross = 0.0
    maximum_target_absolute_net = 0.0
    nonzero_allocations = 0

    for index in range(start, end + 1):
        old_quantity = quantity.copy()
        open_now = panel["future_open"][index]
        if np.any((old_quantity != 0) & (~np.isfinite(open_now) | (open_now <= 0))):
            raise ValueError("missing live execution open")
        if index == end:
            weights = np.zeros(len(SYMBOLS))
            eligible = 0
        else:
            weights, eligible = basis_weights(
                panel, index, signal_delay_days=signal_delay_days, invert=invert,
            )
        quantity = np.divide(
            weights * CAPITAL, open_now,
            out=np.zeros_like(weights), where=np.isfinite(open_now) & (open_now > 0),
        )
        delta = quantity - old_quantity
        delta_notional = np.abs(delta) * np.nan_to_num(open_now, nan=0.0)
        cost_by_symbol = delta_notional * cost_bps / 10_000.0
        traded = delta != 0
        if np.any(traded):
            prior = panel["future_turnover"][index - 28:index]
            median_turnover = np.nanmedian(prior, axis=0)
            participation = np.divide(
                delta_notional, median_turnover, out=np.full(len(SYMBOLS), np.inf),
                where=np.isfinite(median_turnover) & (median_turnover > 0),
            )
            maximum_participation = max(maximum_participation, float(np.max(participation[traded])))
            capacity_breaches += int(np.count_nonzero(traded & (participation > 0.0025)))
            nonzero_allocations += int(np.count_nonzero(traded))

        funding_by_symbol = np.zeros(len(SYMBOLS))
        if index < end and not zero_funding:
            live = quantity != 0
            rates = panel["funding_rate_inside_interval"][index]
            events = panel["funding_events_inside_interval"][index]
            if np.any(live & (~np.isfinite(rates) | (events <= 0))):
                raise ValueError("missing live inside-interval funding")
            funding_by_symbol[live] = -quantity[live] * open_now[live] * rates[live]
        price_by_symbol = np.zeros(len(SYMBOLS))
        if index < end:
            next_open = panel["future_open"][index + 1]
            if np.any((quantity != 0) & (~np.isfinite(next_open) | (next_open <= 0))):
                raise ValueError("missing next open while position live")
            price_by_symbol = quantity * (
                np.nan_to_num(next_open, nan=0.0) - np.nan_to_num(open_now, nan=0.0)
            )

        if np.any(quantity != 0):
            adverse_move = np.where(
                quantity > 0,
                quantity * (panel["future_low"][index] - open_now),
                quantity * (panel["future_high"][index] - open_now),
            )
            stress_equity = CAPITAL + cumulative + float(
                funding_by_symbol.sum() - cost_by_symbol.sum() + adverse_move.sum()
            )
            maintenance = 0.05 * float(
                np.sum(np.abs(quantity) * panel["future_high"][index])
            )
            minimum_margin_buffer = min(minimum_margin_buffer, stress_equity / maintenance)

        net_by_symbol = price_by_symbol + funding_by_symbol - cost_by_symbol
        net = float(net_by_symbol.sum())
        cumulative += net
        for name, values in (
            ("price", price_by_symbol), ("funding", funding_by_symbol), ("cost", cost_by_symbol),
        ):
            components[name] += values
        maximum_target_gross = max(maximum_target_gross, float(np.abs(weights).sum()))
        maximum_target_absolute_net = max(maximum_target_absolute_net, abs(float(weights.sum())))
        daily_rows.append({
            "day_ms": int(days[index]), "eligible_symbols": eligible,
            "price_pnl_usd": float(price_by_symbol.sum()),
            "funding_pnl_usd": float(funding_by_symbol.sum()),
            "cost_usd": float(cost_by_symbol.sum()), "net_pnl_usd": net,
            "turnover_usd": float(delta_notional.sum()),
        })

    daily = np.asarray([float(row["net_pnl_usd"]) for row in daily_rows])
    total = float(daily.sum())
    equity = CAPITAL + np.cumsum(daily)
    peaks = np.maximum.accumulate(np.concatenate(([CAPITAL], equity)))
    drawdown = (peaks[1:] - equity) / peaks[1:]
    returns = daily / CAPITAL
    std = float(np.std(returns, ddof=1))
    gross_loss = float(-daily[daily < 0].sum())
    scored_days = np.asarray([int(row["day_ms"]) for row in daily_rows], dtype=np.int64)
    years = scored_days.astype("datetime64[ms]").astype("datetime64[Y]").astype(str)
    months = scored_days.astype("datetime64[ms]").astype("datetime64[M]").astype(str)
    quarters = np.asarray([f"{value[:4]}Q{(int(value[5:7]) - 1) // 3 + 1}" for value in months])
    year_pnl = {year: float(daily[years == year].sum()) for year in sorted(set(years))}
    quarter_pnl = {quarter: float(daily[quarters == quarter].sum()) for quarter in sorted(set(quarters))}
    symbol_net = components["price"] + components["funding"] - components["cost"]
    symbol_pnl = {symbol: float(symbol_net[column]) for column, symbol in enumerate(SYMBOLS)}
    positive_symbol = symbol_net[symbol_net > 0]
    split_day = int(np.datetime64("2024-01-01", "ms").astype(np.int64))
    split = int(np.searchsorted(scored_days, split_day))
    return {
        "cost_bps": cost_bps, "signal_delay_days": signal_delay_days,
        "invert": invert, "zero_funding": zero_funding,
        "net_pnl_usd": total, "annualized_return": total / CAPITAL / (daily.size / 365.25),
        "daily_sharpe": float(np.mean(returns) / std * np.sqrt(365.25)) if std > 0 else 0.0,
        "profit_factor": float(daily[daily > 0].sum() / gross_loss) if gross_loss > 0 else 999.0,
        "maximum_drawdown_fraction": float(np.max(drawdown)),
        "chronological_half_pnl_usd": [float(daily[:split].sum()), float(daily[split:].sum())],
        "year_pnl_usd": year_pnl, "quarter_pnl_usd": quarter_pnl,
        "positive_years": sum(value > 0 for value in year_pnl.values()),
        "positive_quarters": sum(value > 0 for value in quarter_pnl.values()),
        "leave_best_year_pnl_usd": total - max(year_pnl.values()),
        "leave_best_symbol_pnl_usd": total - max(symbol_pnl.values()),
        "maximum_positive_symbol_pnl_share": float(np.max(positive_symbol) / np.sum(positive_symbol)) if positive_symbol.size else 1.0,
        "symbol_pnl_usd": symbol_pnl,
        "price_pnl_usd": float(components["price"].sum()),
        "funding_pnl_usd": float(components["funding"].sum()),
        "cost_usd": float(components["cost"].sum()),
        "nonzero_allocations": nonzero_allocations,
        "maximum_participation": maximum_participation,
        "capacity_breaches": capacity_breaches,
        "scalable_capital_usd": CAPITAL * 0.0025 / maximum_participation if maximum_participation > 0 else 0.0,
        "minimum_margin_buffer": minimum_margin_buffer if np.isfinite(minimum_margin_buffer) else 0.0,
        "maximum_target_gross": maximum_target_gross,
        "maximum_target_absolute_net": maximum_target_absolute_net,
        "ledger_reconciliation_error_usd": total - float(
            components["price"].sum() + components["funding"].sum() - components["cost"].sum()
        ),
        "daily": daily_rows,
    }


def evaluate(panel: dict[str, np.ndarray]) -> dict[str, object]:
    baseline = replay(panel, cost_bps=10.0)
    adverse = replay(panel, cost_bps=20.0)
    zero_funding = replay(panel, cost_bps=10.0, zero_funding=True)
    inverted = replay(panel, cost_bps=0.0, invert=True)
    delayed = replay(panel, cost_bps=20.0, signal_delay_days=1)
    floors = {
        "baseline_and_adverse_positive": baseline["net_pnl_usd"] > 0 and adverse["net_pnl_usd"] > 0,
        "baseline_annualized_at_least_8pct": baseline["annualized_return"] >= 0.08,
        "adverse_annualized_at_least_5pct": adverse["annualized_return"] >= 0.05,
        "baseline_sharpe_at_least_0_8": baseline["daily_sharpe"] >= 0.8,
        "baseline_profit_factor_at_least_1_1": baseline["profit_factor"] >= 1.1,
        "maximum_drawdown_at_most_15pct": max(baseline["maximum_drawdown_fraction"], adverse["maximum_drawdown_fraction"]) <= 0.15,
        "both_halves_positive": all(value > 0 for value in baseline["chronological_half_pnl_usd"]),
        "at_least_3_positive_years": baseline["positive_years"] >= 3,
        "at_least_10_positive_quarters": baseline["positive_quarters"] >= 10,
        "leave_best_year_and_symbol_positive": baseline["leave_best_year_pnl_usd"] > 0 and baseline["leave_best_symbol_pnl_usd"] > 0,
        "maximum_positive_symbol_share_at_most_35pct": baseline["maximum_positive_symbol_pnl_share"] <= 0.35,
        "at_least_500_nonzero_allocations": baseline["nonzero_allocations"] >= 500,
        "zero_funding_retains_at_least_80pct": baseline["net_pnl_usd"] > 0 and zero_funding["net_pnl_usd"] >= 0.8 * baseline["net_pnl_usd"],
        "inverted_signal_loses_before_costs": inverted["net_pnl_usd"] < 0,
        "delayed_adverse_both_halves_positive": all(value > 0 for value in delayed["chronological_half_pnl_usd"]),
        "capacity_and_5m_scalability": baseline["capacity_breaches"] == 0 and baseline["scalable_capital_usd"] >= 5_000_000.0,
        "adverse_margin_buffer_at_least_5": adverse["minimum_margin_buffer"] >= 5.0,
        "exposure_and_ledger_reconcile": baseline["maximum_target_gross"] <= 1.0 + 1e-12 and baseline["maximum_target_absolute_net"] <= 0.001 + 1e-12 and abs(baseline["ledger_reconciliation_error_usd"]) < 0.01,
    }
    floors = {key: bool(value) for key, value in floors.items()}
    compact = {
        name: {key: value for key, value in scenario.items() if key != "daily"}
        for name, scenario in (
            ("baseline", baseline), ("adverse", adverse), ("zero_funding", zero_funding),
            ("inverted_zero_cost", inverted), ("delayed_adverse_1d", delayed),
        )
    }
    return {
        "schema_version": "1.0", "candidate_id": "L017-BYBIT-DAILY-CROSS-SECTIONAL-BASIS",
        "phase": "DEVELOPMENT", "contract_sha256": CONTRACT_SHA256,
        "kline_manifest_sha256": KLINE_MANIFEST_SHA256,
        "funding_manifest_sha256": FUNDING_MANIFEST_SHA256,
        "parameters_optimized": False, "scenarios": compact, "floors": floors,
        "verdict": "DEVELOPMENT_PASS" if all(floors.values()) else "DEVELOPMENT_FAIL",
        "binance_2026_selection_acquired": False, "test_confirmation_opened": False,
        "baseline_daily_ledger": baseline["daily"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kline-root", type=Path, required=True)
    parser.add_argument("--funding-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"output already exists: {args.output}")
    result = evaluate(load_panel(args.kline_root, args.funding_root))
    result["engine_sha256"] = sha256_file(Path(__file__))
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps({
        "output": str(args.output), "output_sha256": sha256_file(args.output),
        "verdict": result["verdict"], "floors": result["floors"],
        "scenarios": {
            name: {key: value for key, value in scenario.items() if key in {
                "net_pnl_usd", "annualized_return", "daily_sharpe", "profit_factor",
                "maximum_drawdown_fraction", "chronological_half_pnl_usd", "positive_years",
                "positive_quarters", "price_pnl_usd", "funding_pnl_usd", "cost_usd",
                "scalable_capital_usd", "minimum_margin_buffer", "nonzero_allocations",
            }} for name, scenario in result["scenarios"].items()
        },
    }, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
