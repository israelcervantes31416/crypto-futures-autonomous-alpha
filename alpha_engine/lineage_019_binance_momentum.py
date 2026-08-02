"""Frozen Binance TRAIN replication for Lineage-019 broad momentum."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from alpha_engine.lineage_018_momentum import (
    ADVERSE, BASELINE, CANDIDATE, INVERTED, ZERO_COST, _compact,
)
from alpha_engine.multi_horizon import simulate


CAPITAL = 100_000.0
CACHE_SHA256 = "f4df986f0cbe971fe957f884f96631af7330c5b266361fb995d1f6357e127e22"
CONTRACT_SHA256 = "0d1fa8da6a3dce9d90100046dda91e56a33d4b3cef39ec7e9f4fc3997a4a7120"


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
        "day_ms", "symbols", "membership", "execution_open",
        "execution_quote_volume", "close", "high", "low", "quote_volume",
        "funding_cash_full_per_unit", "funding_cash_after_entry_per_unit",
        "funding_cash_before_exit_per_unit",
    }
    if not required.issubset(data):
        raise ValueError("B24 TRAIN schema mismatch")
    days = data["day_ms"].astype(np.int64)
    if days[0] != int(np.datetime64("2020-01-01", "ms").astype(np.int64)):
        raise ValueError("unexpected TRAIN start")
    if days[-1] != int(np.datetime64("2024-12-31", "ms").astype(np.int64)):
        raise ValueError("unexpected TRAIN end")
    if np.any(np.diff(days) != 86_400_000):
        raise ValueError("TRAIN daily grid incomplete")
    data["day_ms"] = days
    return data


def _run(
    candidate, data: dict[str, np.ndarray], execution,
) -> tuple[dict[str, object], np.ndarray, list[dict[str, object]]]:
    daily = np.zeros(data["day_ms"].size)
    ledger: list[dict[str, object]] = []
    result = simulate(
        candidate, data, daily_output=daily, execution_config=execution,
        reference_capital=CAPITAL, ledger_output=ledger,
    )
    active = np.flatnonzero(np.cumsum(np.abs(daily)) > 0)
    first = int(active[0]) if active.size else 0
    sample = daily[first:]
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
    symbols = [str(value) for value in data["symbols"]]
    symbol_index = {symbol: column for column, symbol in enumerate(symbols)}
    day_to_index = {int(value): index for index, value in enumerate(data["day_ms"])}
    quantity = np.zeros((data["day_ms"].size, len(symbols)))
    for row in ledger:
        start = day_to_index[int(row["campaign_entry_day_ms"])]
        stop = day_to_index[int(row["exit_day_ms"])]
        quantity[start:stop, symbol_index[str(row["symbol"])]] += float(row["quantity"])
    cumulative_before = np.concatenate(([0.0], np.cumsum(daily[:-1])))
    minimum_buffer = float("inf")
    maximum_gross = 0.0
    maximum_absolute_net = 0.0
    for index, q in enumerate(quantity):
        if not np.any(q):
            continue
        open_now = data["execution_open"][index]
        marked = q * np.nan_to_num(open_now, nan=0.0)
        maximum_gross = max(maximum_gross, float(np.abs(marked).sum() / CAPITAL))
        maximum_absolute_net = max(maximum_absolute_net, abs(float(marked.sum() / CAPITAL)))
        live = q != 0
        if np.any(live & (~np.isfinite(data["high"][index]) | ~np.isfinite(data["low"][index]))):
            raise ValueError("missing live daily stress price")
        adverse_move = np.where(
            q > 0, q * (np.nan_to_num(data["low"][index]) - np.nan_to_num(open_now)),
            q * (np.nan_to_num(data["high"][index]) - np.nan_to_num(open_now)),
        )
        equity = CAPITAL + cumulative_before[index] + float(adverse_move.sum())
        maintenance = 0.05 * float(
            np.sum(np.abs(q[live]) * data["high"][index, live])
        )
        minimum_buffer = min(minimum_buffer, equity / maintenance)
    return {
        "minimum_margin_buffer": minimum_buffer if np.isfinite(minimum_buffer) else 0.0,
        "maximum_marked_gross": maximum_gross,
        "maximum_marked_absolute_net": maximum_absolute_net,
    }


def evaluate(data: dict[str, np.ndarray]) -> tuple[dict[str, object], list[dict[str, object]]]:
    baseline, _, baseline_ledger = _run(CANDIDATE, data, BASELINE)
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
    half_data = dict(data)
    half_data["execution_quote_volume"] = data["execution_quote_volume"] * 0.5
    half_volume, _, _ = _run(CANDIDATE, half_data, BASELINE)
    base, adv = _compact(baseline), _compact(adverse)
    zero, inv = _compact(zero_funding), _compact(inverted)
    delay, half = _compact(delayed), _compact(half_volume)
    margin = _margin_metrics(data, adverse_daily, adverse_ledger)
    participations = [
        max(float(row["entry_participation"]), float(row["exit_participation"]))
        for row in baseline_ledger
    ]
    maximum_participation = max(participations, default=0.0)
    scalable = CAPITAL * 0.02 / maximum_participation if maximum_participation > 0 else 0.0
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
        "at_least_4_positive_years_and_12_quarters": base["positive_years"] >= 4 and base["positive_quarters"] >= 12,
        "leave_best_year_and_symbol_positive": leave_best_year > 0 and base["leave_best_symbol_pnl_usd"] > 0,
        "maximum_symbol_share_at_most_40pct": base["maximum_single_symbol_share"] is not None and base["maximum_single_symbol_share"] <= 0.40,
        "at_least_1500_campaigns": base["campaigns"] >= 1500,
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
        "schema_version": "1.0",
        "lineage_id": "M03-LINEAGE-019-BINANCE-BROAD-MOMENTUM-CAPACITY-REPLICATION",
        "candidate_id": CANDIDATE.candidate_id, "candidate_hash": CANDIDATE.candidate_hash,
        "phase": "DEVELOPMENT_TARGET_VENUE_REPLICATION",
        "contract_sha256": CONTRACT_SHA256, "cache_sha256": CACHE_SHA256,
        "parameters_changed_after_bybit_selection": False,
        "scenarios": {
            "baseline": base, "adverse": adv, "zero_funding": zero,
            "inverted_zero_cost": inv, "delayed_adverse_1d": delay,
            "half_execution_volume": half,
        },
        "floors": floors,
        "verdict": "DEVELOPMENT_PASS" if all(floors.values()) else "DEVELOPMENT_FAIL",
        "binance_2026_selection_acquired": False, "test_confirmation_opened": False,
    }, baseline_ledger


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=Path("data/derived/b24/train_daily.npz"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ledger-output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.ledger_output.exists():
        raise FileExistsError("result or ledger output exists")
    result, ledger = evaluate(load_cache(args.cache))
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
