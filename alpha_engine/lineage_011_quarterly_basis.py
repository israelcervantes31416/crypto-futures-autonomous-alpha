"""Causal replay for frozen Lineage-011 COIN-M quarterly basis convergence."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import uuid
from dataclasses import asdict, dataclass
from datetime import timezone
from pathlib import Path
from typing import Mapping

import numpy as np

from alpha_engine.lineage_011_data import (
    DELIVERY_SYMBOLS,
    SPOT_SYMBOL,
    expiry_from_symbol,
    sha256_file,
)


HOUR_MS = 3_600_000
DAY_MS = 24 * HOUR_MS
CAPITAL_USD = 100_000.0
CONTRACT_FACE_USD = 100.0
ENTRY_BASIS_FLOOR = 0.10
MAINTENANCE_RATE = 0.05
PARTICIPATION = 0.01
CONTRACT_SHA256 = "29109c08f682c8edaf7466a7ed0be6cc0eeca714f2be6351b3ab14b3dc7e33dd"


@dataclass(frozen=True)
class CostProfile:
    name: str
    spot_fee: float
    spot_slippage: float
    futures_fee: float
    futures_slippage: float
    transfer_delay_hours: int


BASELINE = CostProfile("baseline", 0.0010, 0.0002, 0.0005, 0.0003, 1)
ADVERSE = CostProfile("adverse", 0.0010, 0.0010, 0.0005, 0.0010, 6)
ZERO = CostProfile("zero_cost_control", 0.0, 0.0, 0.0, 0.0, 1)


def _load_npz(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive:
        result = {key: archive[key] for key in archive.files}
    times = result["open_time_ms"].astype(np.int64)
    if times.size == 0 or np.any(np.diff(times) <= 0):
        raise ValueError(f"invalid time order: {path}")
    result["open_time_ms"] = times
    return result


def load_verified_dataset(root: Path) -> tuple[dict[str, np.ndarray], dict[str, dict[str, np.ndarray]], dict[str, object]]:
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["contract_sha256"] != CONTRACT_SHA256:
        raise ValueError("dataset contract hash mismatch")
    if manifest["eth_acquired"] or manifest["observations_2025_or_later_acquired"]:
        raise ValueError("sealed data contamination")
    expected = {(str(row["kind"]), str(row["symbol"])): row for row in manifest["artifacts"]}
    allowed = {("spot", SPOT_SYMBOL)} | {("delivery", symbol) for symbol in DELIVERY_SYMBOLS}
    if set(expected) != allowed:
        raise ValueError("dataset artifact allowlist mismatch")
    loaded: dict[tuple[str, str], dict[str, np.ndarray]] = {}
    for identity, row in expected.items():
        path = root / str(row["relative_path"])
        if sha256_file(path) != row["sha256"]:
            raise ValueError(f"derived artifact checksum mismatch: {identity}")
        loaded[identity] = _load_npz(path)
    return (
        loaded[("spot", SPOT_SYMBOL)],
        {symbol: loaded[("delivery", symbol)] for symbol in DELIVERY_SYMBOLS},
        manifest,
    )


def _index_at(series: Mapping[str, np.ndarray], timestamp_ms: int) -> int:
    times = series["open_time_ms"]
    index = int(np.searchsorted(times, timestamp_ms))
    if index >= times.size or int(times[index]) != timestamp_ms:
        raise ValueError(f"missing exact causal bar at {timestamp_ms}")
    return index


def _value(series: Mapping[str, np.ndarray], field: str, timestamp_ms: int) -> float:
    return float(series[field][_index_at(series, timestamp_ms)])


def _causal_mark(series: Mapping[str, np.ndarray], field: str, timestamp_ms: int) -> tuple[float, int]:
    """Return the latest closed/open-time observation, never a future bar.

    Static archives contain a few genuine hourly gaps.  Intermediate equity
    marks may carry the last observation for at most two hours; decisions and
    executions continue to require their exact frozen bar.
    """
    times = series["open_time_ms"]
    index = int(np.searchsorted(times, timestamp_ms, side="right")) - 1
    if index < 0:
        raise ValueError(f"no causal mark at {timestamp_ms}")
    age_hours = (timestamp_ms - int(times[index])) // HOUR_MS
    if age_hours > 2:
        raise ValueError(f"causal mark stale beyond two hours at {timestamp_ms}")
    return float(series[field][index]), int(age_hours)


def _range_indices(series: Mapping[str, np.ndarray], start_ms: int, end_ms: int) -> tuple[int, int]:
    times = series["open_time_ms"]
    first = int(np.searchsorted(times, start_ms))
    stop = int(np.searchsorted(times, end_ms, side="right"))
    if first >= times.size or int(times[first]) != start_ms or stop == 0 or int(times[stop - 1]) != end_ms:
        raise ValueError("missing boundary bar in causal range")
    expected = (end_ms - start_ms) // HOUR_MS + 1
    if stop - first != expected or np.any(np.diff(times[first:stop]) != HOUR_MS):
        raise ValueError("missing internal hourly bar in causal range")
    return first, stop


def simulate_contract(
    symbol: str,
    spot: Mapping[str, np.ndarray],
    future: Mapping[str, np.ndarray],
    profile: CostProfile,
    *,
    signal_delay_hours: int = 0,
    exit_before_expiry_hours: int = 8,
) -> tuple[dict[str, object], tuple[np.ndarray, np.ndarray]]:
    expiry_ms = int(expiry_from_symbol(symbol).timestamp() * 1000)
    decision_close_ms = expiry_ms - 60 * DAY_MS
    decision_bar_ms = decision_close_ms - HOUR_MS
    spot_decision = _value(spot, "close", decision_bar_ms)
    future_decision = _value(future, "close", decision_bar_ms)
    annualized_basis = (future_decision / spot_decision - 1.0) * 365.25 / 60.0
    common: dict[str, object] = {
        "symbol": symbol,
        "expiry_utc": expiry_from_symbol(symbol).astimezone(timezone.utc).isoformat(),
        "profile": profile.name,
        "decision_bar_open_ms": decision_bar_ms,
        "decision_spot_close": spot_decision,
        "decision_future_close": future_decision,
        "annualized_basis": annualized_basis,
        "entered": annualized_basis >= ENTRY_BASIS_FLOOR,
        "signal_delay_hours": signal_delay_hours,
        "exit_before_expiry_hours": exit_before_expiry_hours,
    }
    if not common["entered"]:
        common.update({"net_pnl_usd": 0.0, "data_valid": True})
        return common, (np.asarray([], dtype=np.int64), np.asarray([], dtype=np.float64))

    spot_buy_ms = decision_close_ms + signal_delay_hours * HOUR_MS
    future_entry_ms = spot_buy_ms + profile.transfer_delay_hours * HOUR_MS
    future_exit_ms = expiry_ms - exit_before_expiry_hours * HOUR_MS
    spot_sell_ms = future_exit_ms + profile.transfer_delay_hours * HOUR_MS
    if future_entry_ms >= future_exit_ms:
        raise ValueError("entry is not before exit")

    spot_buy_open = _value(spot, "open", spot_buy_ms)
    future_entry_open = _value(future, "open", future_entry_ms)
    future_exit_open = _value(future, "open", future_exit_ms)
    spot_sell_open = _value(spot, "open", spot_sell_ms)
    spot_buy_fill = spot_buy_open * (1.0 + profile.spot_slippage)
    future_entry_fill = future_entry_open * (1.0 - profile.futures_slippage)
    future_exit_fill = future_exit_open * (1.0 + profile.futures_slippage)
    spot_sell_fill = spot_sell_open * (1.0 - profile.spot_slippage)

    coin_bought = CAPITAL_USD / (spot_buy_fill * (1.0 + profile.spot_fee))
    contracts = math.floor(coin_bought * future_entry_fill / CONTRACT_FACE_USD)
    face_usd = contracts * CONTRACT_FACE_USD
    if contracts <= 0 or face_usd > coin_bought * future_entry_fill + 1e-9:
        raise ValueError("invalid inverse hedge rounding")
    future_entry_fee_coin = face_usd / future_entry_fill * profile.futures_fee
    inverse_pnl_coin = face_usd * (1.0 / future_exit_fill - 1.0 / future_entry_fill)
    future_exit_fee_coin = face_usd / future_exit_fill * profile.futures_fee
    final_coin = coin_bought - future_entry_fee_coin + inverse_pnl_coin - future_exit_fee_coin
    final_cash = final_coin * spot_sell_fill * (1.0 - profile.spot_fee)
    net_pnl = final_cash - CAPITAL_USD

    leg_notionals = {
        "spot_buy": CAPITAL_USD / (1.0 + profile.spot_fee),
        "future_entry": face_usd,
        "future_exit": face_usd,
        "spot_sell": final_coin * spot_sell_fill,
    }
    prior_volumes = {
        "spot_buy": _value(spot, "quote_or_base_volume", spot_buy_ms - HOUR_MS),
        "future_entry": _value(future, "volume", future_entry_ms - HOUR_MS) * CONTRACT_FACE_USD,
        "future_exit": _value(future, "volume", future_exit_ms - HOUR_MS) * CONTRACT_FACE_USD,
        "spot_sell": _value(spot, "quote_or_base_volume", spot_sell_ms - HOUR_MS),
    }
    capacity_scale = min(
        PARTICIPATION * prior_volumes[name] / leg_notionals[name] for name in leg_notionals
    )
    scalable_capital = CAPITAL_USD * capacity_scale

    future_first, future_stop = _range_indices(future, future_entry_ms, future_exit_ms)
    future_highs = future["high"][future_first:future_stop]
    equity_coin_high = coin_bought - future_entry_fee_coin + face_usd * (
        1.0 / future_highs - 1.0 / future_entry_fill
    )
    maintenance_coin = face_usd / future_highs * MAINTENANCE_RATE
    maintenance_ratios = equity_coin_high / maintenance_coin
    minimum_maintenance_ratio = float(np.min(maintenance_ratios))

    # Hourly equity: unhedged coin during transfer, marked inverse short while
    # open, and unhedged final coin after close.  Final cash is exact at sale.
    path_times = np.arange(spot_buy_ms, spot_sell_ms + HOUR_MS, HOUR_MS, dtype=np.int64)
    path_equity = np.empty(path_times.size, dtype=np.float64)
    maximum_mark_staleness_hours = 0
    for index, timestamp in enumerate(path_times):
        if timestamp < future_entry_ms:
            mark_spot, stale = _causal_mark(spot, "close", int(timestamp))
            maximum_mark_staleness_hours = max(maximum_mark_staleness_hours, stale)
            path_equity[index] = coin_bought * mark_spot
        elif timestamp < future_exit_ms:
            mark_future, stale_future = _causal_mark(future, "close", int(timestamp))
            mark_spot, stale_spot = _causal_mark(spot, "close", int(timestamp))
            maximum_mark_staleness_hours = max(
                maximum_mark_staleness_hours, stale_future, stale_spot
            )
            coin_equity = coin_bought - future_entry_fee_coin + face_usd * (
                1.0 / mark_future - 1.0 / future_entry_fill
            )
            path_equity[index] = coin_equity * mark_spot
        elif timestamp < spot_sell_ms:
            mark_spot, stale = _causal_mark(spot, "close", int(timestamp))
            maximum_mark_staleness_hours = max(maximum_mark_staleness_hours, stale)
            path_equity[index] = final_coin * mark_spot
        else:
            path_equity[index] = final_cash

    common.update({
        "data_valid": True,
        "spot_buy_ms": spot_buy_ms,
        "future_entry_ms": future_entry_ms,
        "future_exit_ms": future_exit_ms,
        "spot_sell_ms": spot_sell_ms,
        "spot_buy_fill": spot_buy_fill,
        "future_entry_fill": future_entry_fill,
        "future_exit_fill": future_exit_fill,
        "spot_sell_fill": spot_sell_fill,
        "coin_bought": coin_bought,
        "contracts": contracts,
        "face_usd": face_usd,
        "future_entry_fee_coin": future_entry_fee_coin,
        "inverse_pnl_coin": inverse_pnl_coin,
        "future_exit_fee_coin": future_exit_fee_coin,
        "final_coin": final_coin,
        "final_cash_usd": final_cash,
        "net_pnl_usd": net_pnl,
        "ledger_reconciliation_error_usd": final_cash - (CAPITAL_USD + net_pnl),
        "prior_closed_hour_volume_usd": prior_volumes,
        "leg_notional_usd": leg_notionals,
        "scalable_capital_usd": scalable_capital,
        "reference_capacity_pass": capacity_scale >= 1.0,
        "minimum_maintenance_ratio": minimum_maintenance_ratio,
        "maximum_causal_mark_staleness_hours": maximum_mark_staleness_hours,
    })
    return common, (path_times, path_equity)


def _summary(records: list[dict[str, object]], paths: list[tuple[np.ndarray, np.ndarray]]) -> dict[str, object]:
    entered = [row for row in records if row["entered"]]
    total_pnl = float(sum(float(row["net_pnl_usd"]) for row in records))
    first_decision = min(int(row["decision_bar_open_ms"]) + HOUR_MS for row in records)
    last_expiry = max(int(expiry_from_symbol(str(row["symbol"])).timestamp() * 1000) for row in records)
    observation_years = (last_expiry - first_decision) / (365.25 * DAY_MS)
    cumulative = 0.0
    all_equity = [CAPITAL_USD]
    for row, (_, path) in zip(records, paths):
        if path.size:
            all_equity.extend((path + cumulative).tolist())
        cumulative += float(row["net_pnl_usd"])
    equity = np.asarray(all_equity)
    peaks = np.maximum.accumulate(equity)
    max_drawdown = float(np.max((peaks - equity) / peaks))
    positive = [float(row["net_pnl_usd"]) for row in entered if float(row["net_pnl_usd"]) > 0]
    concentration = max(positive) / sum(positive) if positive else 1.0
    halves = [records[: len(records) // 2], records[len(records) // 2 :]]
    half_pnls = [float(sum(float(row["net_pnl_usd"]) for row in half)) for half in halves]
    year_pnls = {
        str(year): float(sum(
            float(row["net_pnl_usd"]) for row in records
            if expiry_from_symbol(str(row["symbol"])).year == year
        ))
        for year in range(2021, 2025)
    }
    return {
        "profile": records[0]["profile"],
        "data_valid_contracts": sum(bool(row["data_valid"]) for row in records),
        "entered_contracts": len(entered),
        "net_pnl_usd": total_pnl,
        "observation_years": observation_years,
        "fixed_capital_annualized_return": total_pnl / CAPITAL_USD / observation_years,
        "positive_contract_fraction": (
            sum(float(row["net_pnl_usd"]) > 0 for row in entered) / len(entered) if entered else 0.0
        ),
        "maximum_drawdown_fraction": max_drawdown,
        "maximum_single_contract_positive_pnl_share": concentration,
        "chronological_half_pnl_usd": half_pnls,
        "year_pnl_usd_2021_2024": year_pnls,
        "positive_years_2021_2024": sum(value > 0 for value in year_pnls.values()),
        "minimum_scalable_capital_usd": min(
            (float(row["scalable_capital_usd"]) for row in entered), default=0.0
        ),
        "all_reference_capacity_pass": bool(entered) and all(bool(row["reference_capacity_pass"]) for row in entered),
        "minimum_maintenance_ratio": min(
            (float(row["minimum_maintenance_ratio"]) for row in entered), default=0.0
        ),
        "maximum_ledger_reconciliation_error_usd": max(
            (abs(float(row["ledger_reconciliation_error_usd"])) for row in entered), default=0.0
        ),
    }


def evaluate(spot: dict[str, np.ndarray], futures: dict[str, dict[str, np.ndarray]]) -> dict[str, object]:
    scenarios = {
        "baseline": (BASELINE, 0, 8),
        "adverse": (ADVERSE, 0, 8),
        "zero_cost_control": (ZERO, 0, 8),
        "adverse_entry_delayed_24h": (ADVERSE, 24, 8),
        "adverse_exit_24h_before_expiry": (ADVERSE, 0, 24),
    }
    records_by_scenario: dict[str, list[dict[str, object]]] = {}
    summaries: dict[str, dict[str, object]] = {}
    for name, (profile, signal_delay, exit_before) in scenarios.items():
        records: list[dict[str, object]] = []
        paths: list[tuple[np.ndarray, np.ndarray]] = []
        for symbol in DELIVERY_SYMBOLS:
            try:
                record, path = simulate_contract(
                    symbol, spot, futures[symbol], profile,
                    signal_delay_hours=signal_delay, exit_before_expiry_hours=exit_before,
                )
            except ValueError as exc:
                expiry_ms = int(expiry_from_symbol(symbol).timestamp() * 1000)
                record = {
                    "symbol": symbol,
                    "profile": profile.name,
                    "decision_bar_open_ms": expiry_ms - 60 * DAY_MS - HOUR_MS,
                    "entered": False,
                    "data_valid": False,
                    "net_pnl_usd": 0.0,
                    "failure": str(exc),
                    "signal_delay_hours": signal_delay,
                    "exit_before_expiry_hours": exit_before,
                }
                path = (np.asarray([], dtype=np.int64), np.asarray([], dtype=np.float64))
            record["scenario"] = name
            records.append(record)
            paths.append(path)
        records_by_scenario[name] = records
        summaries[name] = _summary(records, paths)

    baseline = summaries["baseline"]
    adverse = summaries["adverse"]
    zero = summaries["zero_cost_control"]
    gross = float(zero["net_pnl_usd"])
    baseline_cost_drag = gross - float(baseline["net_pnl_usd"])
    reverse_control = -gross - max(0.0, baseline_cost_drag)
    floors = {
        "all_contracts_data_valid": int(baseline["data_valid_contracts"]) == len(DELIVERY_SYMBOLS) and int(adverse["data_valid_contracts"]) == len(DELIVERY_SYMBOLS),
        "entered_contracts_at_least_8": int(baseline["entered_contracts"]) >= 8,
        "baseline_and_adverse_net_positive": float(baseline["net_pnl_usd"]) > 0 and float(adverse["net_pnl_usd"]) > 0,
        "annualized_return_baseline_at_least_6pct": float(baseline["fixed_capital_annualized_return"]) >= 0.06,
        "annualized_return_adverse_at_least_4pct": float(adverse["fixed_capital_annualized_return"]) >= 0.04,
        "adverse_positive_contract_fraction_at_least_75pct": float(adverse["positive_contract_fraction"]) >= 0.75,
        "adverse_both_chronological_halves_positive": all(value > 0 for value in adverse["chronological_half_pnl_usd"]),
        "adverse_at_least_3_positive_years_2021_2024": int(adverse["positive_years_2021_2024"]) >= 3,
        "maximum_drawdown_at_most_8pct": max(float(baseline["maximum_drawdown_fraction"]), float(adverse["maximum_drawdown_fraction"])) <= 0.08,
        "baseline_single_contract_share_at_most_30pct": float(baseline["maximum_single_contract_positive_pnl_share"]) <= 0.30,
        "capacity_reference_and_500k": bool(adverse["all_reference_capacity_pass"]) and float(adverse["minimum_scalable_capital_usd"]) >= 500_000.0,
        "adverse_maintenance_buffer_at_least_10x": float(adverse["minimum_maintenance_ratio"]) >= 10.0,
        "reverse_position_control_negative": reverse_control < 0,
        "adverse_24h_entry_delay_positive": float(summaries["adverse_entry_delayed_24h"]["net_pnl_usd"]) > 0,
        "adverse_24h_preexpiry_exit_positive": float(summaries["adverse_exit_24h_before_expiry"]["net_pnl_usd"]) > 0,
        "ledger_reconciles_below_one_cent": max(float(baseline["maximum_ledger_reconciliation_error_usd"]), float(adverse["maximum_ledger_reconciliation_error_usd"])) < 0.01,
    }
    return {
        "schema_version": "1.0",
        "candidate_id": "L011-BTC-COIN-M-DELIVERY-BASIS-60D-10PCT",
        "phase": "DEVELOPMENT",
        "contract_sha256": CONTRACT_SHA256,
        "parameters_optimized": False,
        "summaries": summaries,
        "reverse_control_net_pnl_usd": reverse_control,
        "floors": floors,
        "verdict": "DEVELOPMENT_PASS" if all(floors.values()) else "DEVELOPMENT_FAIL",
        "sealed_holdout_acquired": False,
        "records": records_by_scenario,
    }


def run(data_root: Path, output_root: Path) -> dict[str, object]:
    if output_root.exists():
        raise FileExistsError(f"evaluation output already exists: {output_root}")
    spot, futures, _ = load_verified_dataset(data_root)
    result = evaluate(spot, futures)
    result["data_manifest_sha256"] = sha256_file(data_root / "manifest.json")
    result["engine_sha256"] = sha256_file(Path(__file__))
    output_root.parent.mkdir(parents=True, exist_ok=True)
    partial = output_root.parent / f"{output_root.name}.partial-{uuid.uuid4().hex}"
    partial.mkdir()
    ledger_path = partial / "ledger.jsonl"
    with ledger_path.open("w", encoding="utf-8", newline="\n") as handle:
        for scenario in result["records"].values():
            for row in scenario:
                handle.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
    compact = dict(result)
    del compact["records"]
    compact["ledger_sha256"] = sha256_file(ledger_path)
    result_path = partial / "result.json"
    result_path.write_text(
        json.dumps(compact, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    partial.rename(output_root)
    return {
        "output_root": str(output_root),
        "result_sha256": sha256_file(output_root / "result.json"),
        "ledger_sha256": compact["ledger_sha256"],
        "verdict": compact["verdict"],
        "summaries": compact["summaries"],
        "floors": compact["floors"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.data_root, args.output_root), indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
