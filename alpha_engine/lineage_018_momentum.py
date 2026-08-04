"""Frozen hourly operational falsification for Lineage-018 broad momentum."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from alpha_engine.core import ExecutionConfig
from alpha_engine.lineage_017_basis_factor import FUNDING_MANIFEST_SHA256, SYMBOLS
from alpha_engine.lineage_018_data import CONTRACT_SHA256, END_MS, HOUR_MS, START_MS
from alpha_engine.multi_horizon import Candidate, simulate


DAY_MS = 24 * HOUR_MS
CAPITAL = 100_000.0
TRADE_START_MS = int(np.datetime64("2022-01-01", "ms").astype(np.int64))
CANDIDATE = Candidate("XS_MOMENTUM", "MOMENTUM", 7, 14, 4)
INVERTED = Candidate("XS_REVERSAL", "REVERSAL", 7, 14, 4)
BASELINE = ExecutionConfig(
    fee_bps=5.5, half_spread_bps=1.0, slippage_bps=1.5,
    impact_coefficient=1.0, participation_cap=0.02, latency_bars=1,
)
ADVERSE = ExecutionConfig(
    fee_bps=6.0, half_spread_bps=2.0, slippage_bps=3.0,
    impact_coefficient=2.0, participation_cap=0.02, latency_bars=1,
)
ZERO_COST = ExecutionConfig(
    fee_bps=0.0, half_spread_bps=0.0, slippage_bps=0.0,
    impact_coefficient=0.0, participation_cap=0.02, latency_bars=1,
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_npz(path: Path, expected_sha: str) -> dict[str, np.ndarray]:
    if sha256_file(path) != expected_sha:
        raise ValueError(f"artifact checksum mismatch: {path.name}")
    with np.load(path, allow_pickle=False) as source:
        return {key: source[key] for key in source.files}


def aggregate_symbol(
    hourly: dict[str, np.ndarray], funding: dict[str, np.ndarray],
) -> dict[str, np.ndarray]:
    times = hourly["open_time_ms"].astype(np.int64)
    expected = np.arange(START_MS, END_MS, HOUR_MS, dtype=np.int64)
    if not np.array_equal(times, expected):
        raise ValueError("hourly grid is incomplete")
    rows = times.size // 24
    shape = (rows, 24)
    open_bars = hourly["open"].reshape(shape)
    high_bars = hourly["high"].reshape(shape)
    low_bars = hourly["low"].reshape(shape)
    close_bars = hourly["close"].reshape(shape)
    turnover_bars = hourly["turnover"].reshape(shape)
    for values in (open_bars, high_bars, low_bars, close_bars):
        if not np.all(np.isfinite(values)) or np.any(values <= 0):
            raise ValueError("invalid hourly price")
    if not np.all(np.isfinite(turnover_bars)) or np.any(turnover_bars < 0):
        raise ValueError("invalid hourly turnover")
    days = np.arange(START_MS, END_MS, DAY_MS, dtype=np.int64)
    full = np.zeros(rows)
    before = np.zeros(rows)
    after = np.zeros(rows)
    events = np.zeros(rows, dtype=np.int64)
    timestamps = funding["timestamp_ms"].astype(np.int64)
    rates = funding["funding_rate"].astype(np.float64)
    if np.any(np.diff(timestamps) <= 0) or not np.all(np.isfinite(rates)):
        raise ValueError("invalid funding series")
    hourly_index = {int(value): index for index, value in enumerate(times)}
    for timestamp, rate in zip(timestamps, rates):
        timestamp = int(timestamp)
        if timestamp < START_MS or timestamp >= END_MS:
            continue
        price_index = hourly_index.get(timestamp)
        if price_index is None:
            raise ValueError("funding event lacks exact hourly mark")
        day_index = (timestamp - START_MS) // DAY_MS
        cash = -float(hourly["open"][price_index]) * float(rate)
        full[day_index] += cash
        events[day_index] += 1
        if (timestamp - int(days[day_index])) // HOUR_MS <= 1:
            before[day_index] += cash
        else:
            after[day_index] += cash
    if np.any(events < 1):
        raise ValueError("daily funding coverage missing")
    return {
        "day_ms": days, "execution_open": open_bars[:, 1],
        "execution_quote_volume": turnover_bars[:, 1],
        "close": close_bars[:, 23], "high": np.max(high_bars, axis=1),
        "low": np.min(low_bars, axis=1), "quote_volume": turnover_bars.sum(axis=1),
        "funding_cash_full_per_unit": full,
        "funding_cash_before_exit_per_unit": before,
        "funding_cash_after_entry_per_unit": after,
        "funding_events": events,
    }


def load_daily(hourly_root: Path, funding_root: Path) -> tuple[dict[str, np.ndarray], dict[str, object]]:
    hourly_manifest_path = hourly_root / "manifest.json"
    hourly_manifest = json.loads(hourly_manifest_path.read_text(encoding="utf-8"))
    if hourly_manifest.get("contract_sha256") != CONTRACT_SHA256:
        raise ValueError("hourly contract mismatch")
    if hourly_manifest.get("binance_2026_acquired") or hourly_manifest.get("test_confirmation_opened"):
        raise ValueError("forbidden hourly boundary flag")
    funding_manifest_path = funding_root / "manifest.json"
    if sha256_file(funding_manifest_path) != FUNDING_MANIFEST_SHA256:
        raise ValueError("funding manifest checksum mismatch")
    funding_manifest = json.loads(funding_manifest_path.read_text(encoding="utf-8"))
    hourly_rows = {str(row["symbol"]): row for row in hourly_manifest["artifacts"]}
    funding_rows = {str(row["symbol"]): row for row in funding_manifest["artifacts"]}
    columns: list[dict[str, np.ndarray]] = []
    for symbol in SYMBOLS:
        hourly_row = hourly_rows.get(symbol)
        funding_row = funding_rows.get(symbol)
        if hourly_row is None or funding_row is None:
            raise ValueError(f"missing allowlisted symbol: {symbol}")
        hourly = _load_npz(hourly_root / str(hourly_row["relative_path"]), str(hourly_row["sha256"]))
        funding = _load_npz(funding_root / str(funding_row["relative_path"]), str(funding_row["sha256"]))
        columns.append(aggregate_symbol(hourly, funding))
    days = columns[0]["day_ms"]
    if any(not np.array_equal(row["day_ms"], days) for row in columns[1:]):
        raise ValueError("daily grids differ")
    data: dict[str, np.ndarray] = {
        "day_ms": days, "symbols": np.asarray(SYMBOLS),
        "trade_start_ms": np.asarray(TRADE_START_MS),
    }
    for key in (
        "execution_open", "execution_quote_volume", "close", "high", "low",
        "quote_volume", "funding_cash_full_per_unit",
        "funding_cash_before_exit_per_unit", "funding_cash_after_entry_per_unit",
        "funding_events",
    ):
        data[key] = np.column_stack([row[key] for row in columns])
    data["membership"] = (
        np.isfinite(data["close"]) & (data["close"] > 0)
        & np.isfinite(data["execution_open"]) & (data["execution_open"] > 0)
        & np.isfinite(data["execution_quote_volume"]) & (data["execution_quote_volume"] > 0)
    )
    return data, {
        "hourly_manifest_sha256": sha256_file(hourly_manifest_path),
        "funding_manifest_sha256": sha256_file(funding_manifest_path),
        "hourly_rows": int(data["day_ms"].size * 24 * len(SYMBOLS)),
        "funding_events": int(data["funding_events"].sum()),
    }


def _run(
    candidate: Candidate, data: dict[str, np.ndarray], execution: ExecutionConfig,
) -> tuple[dict[str, object], np.ndarray, list[dict[str, object]]]:
    daily = np.zeros(data["day_ms"].size)
    ledger: list[dict[str, object]] = []
    result = simulate(
        candidate, data, daily_output=daily, execution_config=execution,
        reference_capital=CAPITAL, ledger_output=ledger,
    )
    active = data["day_ms"] >= TRADE_START_MS
    sample = daily[active]
    std = float(np.std(sample / CAPITAL, ddof=1))
    result["daily_sharpe"] = (
        float(np.mean(sample / CAPITAL) / std * np.sqrt(365.25)) if std > 0 else 0.0
    )
    result["annualized_return"] = float(sample.sum() / CAPITAL / (sample.size / 365.25))
    result["daily_reconciliation_error_usd"] = float(sample.sum() - result["metrics"]["net_pnl"])
    return result, daily, ledger


def _margin_metrics(
    data: dict[str, np.ndarray], daily: np.ndarray, ledger: list[dict[str, object]],
) -> dict[str, float]:
    day_to_index = {int(value): index for index, value in enumerate(data["day_ms"])}
    quantity = np.zeros((data["day_ms"].size, len(SYMBOLS)))
    symbol_index = {symbol: column for column, symbol in enumerate(SYMBOLS)}
    for row in ledger:
        start = day_to_index[int(row["campaign_entry_day_ms"])]
        stop = day_to_index[int(row["exit_day_ms"])]
        column = symbol_index[str(row["symbol"])]
        quantity[start:stop, column] += float(row["quantity"])
    cumulative_before = np.concatenate(([0.0], np.cumsum(daily[:-1])))
    minimum_buffer = float("inf")
    maximum_gross = 0.0
    maximum_absolute_net = 0.0
    for index in range(quantity.shape[0]):
        q = quantity[index]
        if not np.any(q):
            continue
        open_now = data["execution_open"][index]
        marked = q * open_now
        maximum_gross = max(maximum_gross, float(np.abs(marked).sum() / CAPITAL))
        maximum_absolute_net = max(maximum_absolute_net, abs(float(marked.sum() / CAPITAL)))
        adverse_move = np.where(
            q > 0, q * (data["low"][index] - open_now),
            q * (data["high"][index] - open_now),
        )
        equity = CAPITAL + cumulative_before[index] + float(adverse_move.sum())
        maintenance = 0.05 * float(np.sum(np.abs(q) * data["high"][index]))
        minimum_buffer = min(minimum_buffer, equity / maintenance)
    return {
        "minimum_margin_buffer": minimum_buffer if np.isfinite(minimum_buffer) else 0.0,
        "maximum_marked_gross": maximum_gross,
        "maximum_marked_absolute_net": maximum_absolute_net,
    }


def _compact(result: dict[str, object]) -> dict[str, object]:
    metrics = result["metrics"]
    stability = result["stability"]
    execution = result["execution"]
    return {
        "net_pnl_usd": metrics["net_pnl"], "annualized_return": result["annualized_return"],
        "daily_sharpe": result["daily_sharpe"], "profit_factor": metrics["profit_factor"],
        "maximum_drawdown_fraction": metrics["max_drawdown_fraction"],
        "chronological_half_pnl_usd": metrics["chronological_halves_pnl"],
        "positive_quarters": metrics["positive_quarters"],
        "pnl_by_year_usd": stability["pnl_by_year"],
        "positive_years": stability["years_positive"],
        "leave_best_symbol_pnl_usd": stability["leave_best_symbol_pnl"],
        "maximum_single_symbol_share": stability["max_single_symbol_share"],
        "campaigns": metrics["campaigns"], "capacity_breaches": execution["capacity_breaches"],
        "capacity_scaled_entries": execution["capacity_scaled_entries"],
        "annualized_turnover_fraction": execution["annualized_turnover_fraction"],
        "daily_reconciliation_error_usd": result["daily_reconciliation_error_usd"],
    }


def evaluate(data: dict[str, np.ndarray]) -> tuple[dict[str, object], list[dict[str, object]]]:
    baseline, baseline_daily, baseline_ledger = _run(CANDIDATE, data, BASELINE)
    adverse, adverse_daily, adverse_ledger = _run(CANDIDATE, data, ADVERSE)
    zero_data = dict(data)
    for key in (
        "funding_cash_full_per_unit", "funding_cash_before_exit_per_unit",
        "funding_cash_after_entry_per_unit",
    ):
        zero_data[key] = np.zeros_like(data[key])
    zero_funding, _, _ = _run(CANDIDATE, zero_data, BASELINE)
    inverted, _, _ = _run(INVERTED, data, ZERO_COST)
    delayed_data = dict(data)
    delayed_close = np.full_like(data["close"], np.nan)
    delayed_close[1:] = data["close"][:-1]
    delayed_data["close"] = delayed_close
    delayed, _, _ = _run(CANDIDATE, delayed_data, ADVERSE)
    half_volume_data = dict(data)
    half_volume_data["execution_quote_volume"] = data["execution_quote_volume"] * 0.5
    half_volume, _, _ = _run(CANDIDATE, half_volume_data, BASELINE)
    margin = _margin_metrics(data, adverse_daily, adverse_ledger)
    participations = [
        max(float(row["entry_participation"]), float(row["exit_participation"]))
        for row in baseline_ledger
    ]
    maximum_participation = max(participations, default=0.0)
    scalable = CAPITAL * 0.02 / maximum_participation if maximum_participation > 0 else 0.0
    base = _compact(baseline)
    adv = _compact(adverse)
    zero = _compact(zero_funding)
    inv = _compact(inverted)
    delay = _compact(delayed)
    half = _compact(half_volume)
    base.update({
        **margin, "maximum_participation": maximum_participation,
        "scalable_capital_usd": scalable,
    })
    total = float(base["net_pnl_usd"])
    years = base["pnl_by_year_usd"]
    leave_best_year = total - max(years.values())
    floors = {
        "baseline_and_adverse_positive": total > 0 and adv["net_pnl_usd"] > 0,
        "baseline_annualized_at_least_5pct": base["annualized_return"] >= 0.05,
        "adverse_annualized_at_least_3pct": adv["annualized_return"] >= 0.03,
        "baseline_sharpe_at_least_0_8": base["daily_sharpe"] >= 0.8,
        "baseline_profit_factor_at_least_1_2": base["profit_factor"] >= 1.2,
        "maximum_drawdown_at_most_10pct": max(base["maximum_drawdown_fraction"], adv["maximum_drawdown_fraction"]) <= 0.10,
        "both_halves_positive": all(value > 0 for value in base["chronological_half_pnl_usd"]),
        "at_least_3_positive_years_and_9_quarters": base["positive_years"] >= 3 and base["positive_quarters"] >= 9,
        "leave_best_year_and_symbol_positive": leave_best_year > 0 and base["leave_best_symbol_pnl_usd"] > 0,
        "maximum_symbol_share_at_most_40pct": base["maximum_single_symbol_share"] is not None and base["maximum_single_symbol_share"] <= 0.40,
        "at_least_1000_campaigns": base["campaigns"] >= 1000,
        "zero_funding_retains_at_least_70pct": total > 0 and zero["net_pnl_usd"] >= 0.70 * total,
        "inverted_signal_loses_before_costs": inv["net_pnl_usd"] < 0,
        "delayed_adverse_both_halves_positive": all(value > 0 for value in delay["chronological_half_pnl_usd"]),
        "capacity_and_1m_scalability": base["capacity_breaches"] == 0 and scalable >= 1_000_000.0,
        "adverse_margin_buffer_at_least_10": margin["minimum_margin_buffer"] >= 10.0,
        "half_volume_positive_without_breach": half["net_pnl_usd"] > 0 and half["capacity_breaches"] == 0,
        "ledgers_reconcile": max(abs(base["daily_reconciliation_error_usd"]), abs(adv["daily_reconciliation_error_usd"])) < 0.01,
    }
    floors = {key: bool(value) for key, value in floors.items()}
    return {
        "schema_version": "1.0", "lineage_id": "M03-LINEAGE-018-BYBIT-REPLICATED-BROAD-MOMENTUM",
        "candidate_id": CANDIDATE.candidate_id, "candidate_hash": CANDIDATE.candidate_hash,
        "phase": "DEVELOPMENT_OPERATIONAL_FALSIFICATION", "contract_sha256": CONTRACT_SHA256,
        "parameters_optimized": True, "research_trials": 12,
        "scenarios": {
            "baseline": base, "adverse": adv, "zero_funding": zero,
            "inverted_zero_cost": inv, "delayed_adverse_1d": delay,
            "half_execution_volume": half,
        },
        "floors": floors, "verdict": "DEVELOPMENT_PASS" if all(floors.values()) else "DEVELOPMENT_FAIL",
        "binance_2026_selection_acquired": False, "test_confirmation_opened": False,
    }, baseline_ledger


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hourly-root", type=Path, required=True)
    parser.add_argument("--funding-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ledger-output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.ledger_output.exists():
        raise FileExistsError("result or ledger output exists")
    data, lineage = load_daily(args.hourly_root, args.funding_root)
    result, ledger = evaluate(data)
    result["data_lineage"] = lineage
    result["engine_sha256"] = sha256_file(Path(__file__))
    args.ledger_output.write_text(
        "".join(json.dumps(row, sort_keys=True, allow_nan=False) + "\n" for row in ledger),
        encoding="utf-8", newline="\n",
    )
    result["baseline_ledger"] = {
        "path": str(args.ledger_output), "rows": len(ledger),
        "sha256": sha256_file(args.ledger_output),
    }
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps({
        "output": str(args.output), "output_sha256": sha256_file(args.output),
        "ledger_sha256": result["baseline_ledger"]["sha256"],
        "verdict": result["verdict"], "floors": result["floors"],
        "scenarios": result["scenarios"],
    }, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
