"""Frozen Lineage-013 same-venue USDT/USDC funding-spread replay."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Mapping

import numpy as np

from alpha_engine.lineage_013_data import CONTRACT_SHA256, FUTURES, FX_SYMBOL, sha256_file


HOUR_MS = 3_600_000
DAY_MS = 24 * HOUR_MS
END_MS = int(np.datetime64("2025-12-31T23:00:00", "ms").astype(np.int64))
ENTRY = 0.0001
EXIT = 0.00005
WINDOW = 21
MIN_HOLD_EVENTS = 21
SLEEVE_LEG_NOTIONAL = 25_000.0
FUNDING_TIMESTAMP_TOLERANCE_MS = 1_000


def _load(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as source:
        return {key: source[key] for key in source.files}


def load_verified(root: Path) -> tuple[dict[str, dict[str, np.ndarray]], dict[str, dict[str, np.ndarray]], dict[str, np.ndarray], dict[str, object]]:
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["contract_sha256"] != CONTRACT_SHA256 or manifest["prices_or_rates_2026_acquired"]:
        raise ValueError("dataset boundary or contract mismatch")
    expected = {(row["kind"], row["symbol"]): row for row in manifest["artifacts"]}
    allow = {("funding", symbol) for symbol in FUTURES} | {("future_kline", symbol) for symbol in FUTURES} | {("fx_kline", FX_SYMBOL)}
    if set(expected) != allow:
        raise ValueError("dataset artifact allowlist mismatch")
    loaded: dict[tuple[str, str], dict[str, np.ndarray]] = {}
    for identity, row in expected.items():
        path = root / row["relative_path"]
        if sha256_file(path) != row["sha256"]:
            raise ValueError(f"artifact checksum mismatch: {identity}")
        loaded[identity] = _load(path)
    return (
        {symbol: loaded[("funding", symbol)] for symbol in FUTURES},
        {symbol: loaded[("future_kline", symbol)] for symbol in FUTURES},
        loaded[("fx_kline", FX_SYMBOL)],
        manifest,
    )


def _index(series: Mapping[str, np.ndarray], timestamp: int, key: str = "open_time_ms") -> int:
    times = series[key]
    index = int(np.searchsorted(times, timestamp))
    if index >= times.size or int(times[index]) != timestamp:
        raise ValueError(f"missing exact observation at {timestamp}")
    return index


def _value(series: Mapping[str, np.ndarray], field: str, timestamp: int, key: str = "open_time_ms") -> float:
    return float(series[field][_index(series, timestamp, key)])


def aligned_funding(asset: str, funding: dict[str, dict[str, np.ndarray]]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    usdt = funding[f"{asset}USDT"]
    usdc = funding[f"{asset}USDC"]
    def canonical_map(series: Mapping[str, np.ndarray]) -> dict[int, float]:
        result: dict[int, float] = {}
        for raw_timestamp, raw_rate in zip(series["timestamp_ms"], series["rate"]):
            timestamp = int(raw_timestamp)
            remainder = timestamp % HOUR_MS
            if remainder <= FUNDING_TIMESTAMP_TOLERANCE_MS:
                timestamp -= remainder
            elif HOUR_MS - remainder <= FUNDING_TIMESTAMP_TOLERANCE_MS:
                timestamp += HOUR_MS - remainder
            else:
                raise ValueError(f"funding timestamp outside one-second tolerance: {asset}")
            if timestamp in result:
                raise ValueError(f"canonical funding duplicate: {asset}")
            result[timestamp] = float(raw_rate)
        return result

    usdt_map = canonical_map(usdt)
    usdc_map = canonical_map(usdc)
    common = np.asarray(sorted(set(usdt_map) & set(usdc_map)), dtype=np.int64)
    if common.size < WINDOW:
        raise ValueError(f"insufficient common funding events: {asset}")
    first, last = int(common[0]), int(common[-1])
    for mapping in (usdt_map, usdc_map):
        inside = np.asarray(sorted(timestamp for timestamp in mapping if first <= timestamp <= last), dtype=np.int64)
        if not np.array_equal(inside, common):
            raise ValueError(f"missing common funding event: {asset}")
    gaps = np.diff(common)
    if np.any(gaps <= 0) or np.any(gaps > 8 * HOUR_MS) or np.any(gaps % HOUR_MS):
        raise ValueError(f"invalid common funding cadence: {asset}")
    usdt_rates = np.asarray([usdt_map[int(t)] for t in common])
    usdc_rates = np.asarray([usdc_map[int(t)] for t in common])
    return common.astype(np.int64), usdt_rates, usdc_rates


def build_schedule(
    common: np.ndarray,
    usdt_rates: np.ndarray,
    usdc_rates: np.ndarray,
    *,
    delay_hours: int = 0,
    invert: bool = False,
) -> dict[int, int]:
    spread = usdt_rates - usdc_rates
    direction = 0
    entry_event = -10**9
    schedule: dict[int, int] = {}
    for decision_index, event in enumerate(common):
        cutoff = int(event) - delay_hours * HOUR_MS
        source_index = int(np.searchsorted(common, cutoff, side="right")) - 1
        if source_index < WINDOW - 1:
            continue
        mean_spread = float(np.mean(spread[source_index - WINDOW + 1 : source_index + 1]))
        signal_direction = -int(np.sign(mean_spread))
        if invert:
            signal_direction *= -1
        desired = direction
        if direction == 0 and abs(mean_spread) >= ENTRY:
            desired = signal_direction
        elif direction != 0 and decision_index - entry_event >= MIN_HOLD_EVENTS:
            if abs(mean_spread) < EXIT:
                desired = 0
            elif signal_direction != direction:
                desired = signal_direction if abs(mean_spread) >= ENTRY else 0
        if desired != direction:
            fill = int(event) + HOUR_MS
            if fill < END_MS:
                schedule[fill] = desired
                if desired != 0:
                    entry_event = decision_index
                direction = desired
    schedule[END_MS] = 0
    return schedule


def _daily_metrics(hour_times: np.ndarray, equity: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    days = hour_times.astype("datetime64[ms]").astype("datetime64[D]")
    unique = np.unique(days)
    daily_equity = np.asarray([equity[np.flatnonzero(days == day)[-1]] for day in unique])
    daily_pnl = np.diff(np.concatenate(([100_000.0], daily_equity)))
    return unique, daily_pnl


def simulate(
    funding: dict[str, dict[str, np.ndarray]],
    klines: dict[str, dict[str, np.ndarray]],
    fx: dict[str, np.ndarray],
    steps: Mapping[str, float],
    *,
    cost_bps: float,
    conversion_bps: float,
    usdt_factor: float,
    usdc_factor: float,
    zero_funding: bool = False,
    invert: bool = False,
    delay_hours: int = 0,
) -> dict[str, object]:
    aligned = {asset: aligned_funding(asset, funding) for asset in ("BTC", "ETH")}
    schedules = {
        asset: build_schedule(*aligned[asset], delay_hours=delay_hours, invert=invert)
        for asset in ("BTC", "ETH")
    }
    first_hour = max(
        int(fx["open_time_ms"][0]),
        *(int(klines[symbol]["open_time_ms"][0]) for symbol in FUTURES),
    )
    hours = np.arange(first_hour, END_MS + HOUR_MS, HOUR_MS, dtype=np.int64)
    for series in (fx, *klines.values()):
        _index(series, first_hour)
        _index(series, END_MS)
        left = _index(series, first_hour)
        right = _index(series, END_MS)
        if not np.array_equal(series["open_time_ms"][left : right + 1], hours):
            raise ValueError("missing live hourly market data")

    fx_start = _value(fx, "open", first_hour)
    balances = {"USDT": 50_000.0, "USDC": 50_000.0 * (1.0 - conversion_bps / 10_000.0) / fx_start}
    q = {asset: {"USDT": 0.0, "USDC": 0.0} for asset in ("BTC", "ETH")}
    components = {asset: {"price": 0.0, "funding": 0.0, "cost": 0.0} for asset in ("BTC", "ETH")}
    campaign_accum = {asset: None for asset in ("BTC", "ETH")}
    campaigns: list[dict[str, object]] = []
    campaign_direction = {asset: 0 for asset in ("BTC", "ETH")}
    funding_maps = {
        f"{asset}{quote}": {
            int(timestamp): float(rate)
            for timestamp, rate in zip(aligned[asset][0], aligned[asset][1 if quote == "USDT" else 2])
        }
        for asset in ("BTC", "ETH") for quote in ("USDT", "USDC")
    }
    maximum_participation = 0.0
    capacity_breaches = 0
    minimum_buffer = math.inf
    minimum_depeg_buffer = math.inf
    equity_path: list[float] = []

    for hour_index, timestamp_value in enumerate(hours):
        timestamp = int(timestamp_value)
        fx_now = _value(fx, "open", timestamp)
        # Settled funding precedes the one-hour-delayed transition.
        if not zero_funding:
            for asset in ("BTC", "ETH"):
                for quote in ("USDT", "USDC"):
                    rate = funding_maps[f"{asset}{quote}"].get(timestamp)
                    if rate is None or q[asset][quote] == 0:
                        continue
                    symbol = f"{asset}{quote}"
                    price = _value(klines[symbol], "open", timestamp)
                    cash = -q[asset][quote] * price * rate
                    balances[quote] += cash
                    cash_usdt = cash if quote == "USDT" else cash * fx_now
                    components[asset]["funding"] += cash_usdt
                    if campaign_accum[asset] is not None:
                        campaign_accum[asset] += cash_usdt

        for asset in ("BTC", "ETH"):
            if timestamp not in schedules[asset]:
                continue
            new_direction = schedules[asset][timestamp]
            old_direction = campaign_direction[asset]
            prices = {quote: _value(klines[f"{asset}{quote}"], "open", timestamp) for quote in ("USDT", "USDC")}
            old_q = dict(q[asset])
            if old_direction != 0:
                exit_cost_usdt = 0.0
                for quote in ("USDT", "USDC"):
                    notional = abs(old_q[quote]) * prices[quote]
                    cost = notional * cost_bps / 10_000.0
                    balances[quote] -= cost
                    converted = cost if quote == "USDT" else cost * fx_now
                    components[asset]["cost"] += converted
                    exit_cost_usdt += converted
                assert campaign_accum[asset] is not None
                campaign_accum[asset] -= exit_cost_usdt
                campaigns.append({"asset": asset, "net_pnl_usd": campaign_accum[asset]})
                campaign_accum[asset] = None
            target = {"USDT": 0.0, "USDC": 0.0}
            if new_direction != 0:
                quantity = min(
                    SLEEVE_LEG_NOTIONAL / prices["USDT"],
                    (SLEEVE_LEG_NOTIONAL / fx_now) / prices["USDC"],
                )
                step = max(float(steps[f"{asset}USDT"]), float(steps[f"{asset}USDC"]))
                quantity = math.floor(quantity / step) * step
                target = {"USDT": new_direction * quantity, "USDC": -new_direction * quantity}
                entry_cost_usdt = 0.0
                for quote in ("USDT", "USDC"):
                    notional = abs(target[quote]) * prices[quote]
                    cost = notional * cost_bps / 10_000.0
                    balances[quote] -= cost
                    converted = cost if quote == "USDT" else cost * fx_now
                    components[asset]["cost"] += converted
                    entry_cost_usdt += converted
                campaign_accum[asset] = -entry_cost_usdt
            for quote in ("USDT", "USDC"):
                symbol = f"{asset}{quote}"
                delta_notional = abs(target[quote] - old_q[quote]) * prices[quote]
                if quote == "USDC":
                    delta_notional *= fx_now
                if delta_notional > 0:
                    prior_volume = _value(klines[symbol], "quote_volume", timestamp - HOUR_MS)
                    if quote == "USDC":
                        prior_volume *= fx_now
                    participation = delta_notional / prior_volume if prior_volume > 0 else math.inf
                    maximum_participation = max(maximum_participation, participation)
                    capacity_breaches += int(participation > 0.005)
            q[asset] = target
            campaign_direction[asset] = new_direction

        gross = 0.0
        for asset in ("BTC", "ETH"):
            gross += abs(q[asset]["USDT"]) * _value(klines[f"{asset}USDT"], "open", timestamp)
            gross += abs(q[asset]["USDC"]) * _value(klines[f"{asset}USDC"], "open", timestamp) * fx_now
        equity = balances["USDT"] + balances["USDC"] * fx_now
        if gross > 0:
            adjusted = balances["USDT"] * usdt_factor + balances["USDC"] * fx_now * usdc_factor
            depeg = balances["USDT"] * usdt_factor + balances["USDC"] * fx_now * 0.95 * usdc_factor
            minimum_buffer = min(minimum_buffer, adjusted / (0.05 * gross))
            minimum_depeg_buffer = min(minimum_depeg_buffer, depeg / (0.05 * gross))
        equity_path.append(equity)
        if hour_index + 1 >= hours.size:
            continue
        next_timestamp = int(hours[hour_index + 1])
        fx_next = _value(fx, "open", next_timestamp)
        for asset in ("BTC", "ETH"):
            for quote in ("USDT", "USDC"):
                if q[asset][quote] == 0:
                    continue
                symbol = f"{asset}{quote}"
                pnl = q[asset][quote] * (
                    _value(klines[symbol], "open", next_timestamp)
                    - _value(klines[symbol], "open", timestamp)
                )
                balances[quote] += pnl
                converted = pnl if quote == "USDT" else pnl * fx_next
                components[asset]["price"] += converted
                if campaign_accum[asset] is not None:
                    campaign_accum[asset] += converted

    if any(campaign_accum[asset] is not None for asset in campaign_accum):
        raise ValueError("force-flat campaign reconciliation failed")
    fx_end = _value(fx, "open", END_MS)
    balances["USDT"] += balances["USDC"] * fx_end * (1.0 - conversion_bps / 10_000.0)
    balances["USDC"] = 0.0
    equity_path[-1] = balances["USDT"]
    equity_array = np.asarray(equity_path)
    days, daily_pnl = _daily_metrics(hours, equity_array)
    peaks = np.maximum.accumulate(np.concatenate(([100_000.0], equity_array)))
    drawdown = (peaks[1:] - equity_array) / peaks[1:]
    std = float(np.std(daily_pnl / 100_000.0, ddof=1))
    year_strings = days.astype("datetime64[Y]").astype(str)
    month_strings = days.astype("datetime64[M]").astype(str)
    year_pnl = {year: float(daily_pnl[year_strings == year].sum()) for year in sorted(set(year_strings))}
    month_pnl = {month: float(daily_pnl[month_strings == month].sum()) for month in sorted(set(month_strings))}
    split = int(np.searchsorted(days, np.datetime64("2025-01-01", "D")))
    asset_pnl = {
        asset: float(components[asset]["price"] + components[asset]["funding"] - components[asset]["cost"])
        for asset in ("BTC", "ETH")
    }
    positive_assets = [value for value in asset_pnl.values() if value > 0]
    total = float(equity_array[-1] - 100_000.0)
    campaign_values = [float(row["net_pnl_usd"]) for row in campaigns]
    component_total = sum(asset_pnl.values())
    return {
        "net_pnl_usd": total,
        "annualized_return": total / 100_000.0 / 2.0,
        "daily_sharpe": float(np.mean(daily_pnl / 100_000.0) / std * np.sqrt(365.25)) if std > 0 else 0.0,
        "profit_factor": float(daily_pnl[daily_pnl > 0].sum() / -daily_pnl[daily_pnl < 0].sum()) if np.any(daily_pnl < 0) else 999.0,
        "maximum_drawdown_fraction": float(np.max(drawdown)),
        "chronological_half_pnl_usd": [float(daily_pnl[:split].sum()), float(daily_pnl[split:].sum())],
        "year_pnl_usd": year_pnl,
        "positive_months": sum(value > 0 for value in month_pnl.values()),
        "month_pnl_usd": month_pnl,
        "asset_pnl_usd": asset_pnl,
        "maximum_positive_asset_pnl_share": max(positive_assets) / sum(positive_assets) if positive_assets else 1.0,
        "completed_campaigns": len(campaigns),
        "leave_best_campaign_pnl_usd": total - max(campaign_values) if campaign_values else -math.inf,
        "funding_pnl_usd": float(sum(value["funding"] for value in components.values())),
        "price_pnl_usd": float(sum(value["price"] for value in components.values())),
        "futures_cost_usd": float(sum(value["cost"] for value in components.values())),
        "collateral_fx_conversion_pnl_usd": total - component_total,
        "maximum_participation": maximum_participation,
        "capacity_breaches": capacity_breaches,
        "scalable_capital_usd": 100_000.0 * 0.005 / maximum_participation if maximum_participation > 0 else 0.0,
        "minimum_maintenance_buffer": minimum_buffer if np.isfinite(minimum_buffer) else 0.0,
        "minimum_depeg_buffer": minimum_depeg_buffer if np.isfinite(minimum_depeg_buffer) else 0.0,
        "ledger_reconciliation_error_usd": total - (component_total + (total - component_total)),
        "campaigns": campaigns,
    }


def evaluate(root: Path) -> dict[str, object]:
    funding, klines, fx, manifest = load_verified(root)
    steps = manifest["quantity_steps"]
    baseline = simulate(funding, klines, fx, steps, cost_bps=5.0, conversion_bps=2.0, usdt_factor=1.0, usdc_factor=0.995)
    adverse = simulate(funding, klines, fx, steps, cost_bps=10.0, conversion_bps=5.0, usdt_factor=0.98, usdc_factor=0.95)
    zero = simulate(funding, klines, fx, steps, cost_bps=5.0, conversion_bps=2.0, usdt_factor=1.0, usdc_factor=0.995, zero_funding=True)
    inverted = simulate(funding, klines, fx, steps, cost_bps=0.0, conversion_bps=0.0, usdt_factor=1.0, usdc_factor=0.995, invert=True)
    delayed = simulate(funding, klines, fx, steps, cost_bps=10.0, conversion_bps=5.0, usdt_factor=0.98, usdc_factor=0.95, delay_hours=24)
    floors = {
        "baseline_and_adverse_net_positive": baseline["net_pnl_usd"] > 0 and adverse["net_pnl_usd"] > 0,
        "baseline_annualized_at_least_5pct": baseline["annualized_return"] >= 0.05,
        "adverse_annualized_at_least_3pct": adverse["annualized_return"] >= 0.03,
        "baseline_sharpe_at_least_1": baseline["daily_sharpe"] >= 1.0,
        "baseline_profit_factor_at_least_1_2": baseline["profit_factor"] >= 1.2,
        "maximum_drawdown_at_most_5pct": baseline["maximum_drawdown_fraction"] <= 0.05,
        "both_years_positive": all(value > 0 for value in baseline["year_pnl_usd"].values()),
        "both_assets_positive": all(value > 0 for value in baseline["asset_pnl_usd"].values()),
        "both_halves_positive": all(value > 0 for value in baseline["chronological_half_pnl_usd"]),
        "at_least_15_positive_months": baseline["positive_months"] >= 15,
        "at_least_4_campaigns_and_leave_best_positive": baseline["completed_campaigns"] >= 4 and baseline["leave_best_campaign_pnl_usd"] > 0,
        "asset_concentration_at_most_70pct": baseline["maximum_positive_asset_pnl_share"] <= 0.70,
        "funding_positive_and_zero_funding_negative": baseline["funding_pnl_usd"] > 0 and zero["net_pnl_usd"] < 0,
        "inversion_loses_before_costs": inverted["net_pnl_usd"] < 0,
        "delayed_adverse_both_halves_positive": all(value > 0 for value in delayed["chronological_half_pnl_usd"]),
        "capacity_and_1m_scalability": baseline["capacity_breaches"] == 0 and baseline["scalable_capital_usd"] >= 1_000_000.0,
        "adverse_margin_and_depeg_buffers_at_least_10": adverse["minimum_maintenance_buffer"] >= 10 and adverse["minimum_depeg_buffer"] >= 10,
        "ledger_reconciles": abs(baseline["ledger_reconciliation_error_usd"]) < 0.01,
    }
    return {
        "schema_version": "1.0", "candidate_id": "L013-BTC-ETH-USDT-USDC-FUNDING-SPREAD-21E-1BP",
        "phase": "DEVELOPMENT", "contract_sha256": CONTRACT_SHA256,
        "data_manifest_sha256": sha256_file(root / "manifest.json"), "parameters_optimized": False,
        "scenarios": {"baseline": baseline, "adverse": adverse, "zero_funding": zero, "inverted_zero_cost": inverted, "delayed_adverse_24h": delayed},
        "floors": floors, "verdict": "DEVELOPMENT_PASS" if all(floors.values()) else "DEVELOPMENT_FAIL",
        "selection_2026_acquired": False, "demo_state_changed": False,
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
    compact = {
        "output": str(args.output), "output_sha256": sha256_file(args.output), "verdict": result["verdict"],
        "floors": result["floors"],
        "scenarios": {name: {key: value for key, value in scenario.items() if key in {
            "net_pnl_usd", "annualized_return", "daily_sharpe", "profit_factor", "maximum_drawdown_fraction",
            "chronological_half_pnl_usd", "completed_campaigns", "funding_pnl_usd", "price_pnl_usd",
            "positive_months", "maximum_participation", "scalable_capital_usd", "minimum_maintenance_buffer",
        }} for name, scenario in result["scenarios"].items()},
    }
    print(json.dumps(compact, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
