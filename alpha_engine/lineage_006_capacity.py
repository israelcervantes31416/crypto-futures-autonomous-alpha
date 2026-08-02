"""Predeclared quote-volume capacity screen for inverse carry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .lineage_005_carry_replay import REFERENCE_CAPITAL
from .lineage_006_inverse_carry import load_panel


MAX_P95_ENTRY_PARTICIPATION = 0.01
MAX_WORST_ENTRY_PARTICIPATION = 0.05
MAX_P99_SWEEP_PARTICIPATION = 0.001
MAX_WORST_SWEEP_PARTICIPATION = 0.01


def evaluate_capacity(
    *,
    symbols: np.ndarray,
    panel: dict[str, np.ndarray],
    reference_capital: float = REFERENCE_CAPITAL,
) -> dict[str, object]:
    symbols = np.asarray(symbols)
    required = (
        "spot_open",
        "inverse_open",
        "spot_turnover_usd",
        "inverse_volume_usd",
        "funding_total",
        "funding_after_open",
    )
    missing = [name for name in required if name not in panel]
    if missing:
        raise ValueError(f"capacity panel missing: {', '.join(missing)}")
    arrays = {name: np.asarray(panel[name], dtype=np.float64) for name in required}
    shapes = {array.shape for array in arrays.values()}
    if len(shapes) != 1 or next(iter(shapes))[1] != symbols.size:
        raise ValueError("capacity panel shape mismatch")
    if reference_capital <= 0.0:
        raise ValueError("reference capital must be positive")

    slot_capital = reference_capital / symbols.size
    rows: list[dict[str, object]] = []
    for column, symbol_value in enumerate(symbols):
        common = np.logical_and.reduce(
            [np.isfinite(arrays[name][:, column]) for name in arrays]
        )
        finite = np.flatnonzero(common)
        if finite.size < 2:
            raise ValueError(f"insufficient capacity observations: {symbol_value}")
        first, last = int(finite[0]), int(finite[-1])
        active = slice(first, last)
        spot_turnover = arrays["spot_turnover_usd"][active, column]
        inverse_volume = arrays["inverse_volume_usd"][active, column]
        if np.any(spot_turnover <= 0.0) or np.any(inverse_volume <= 0.0):
            raise ValueError(f"non-positive capacity observation: {symbol_value}")
        spot_entry = float(arrays["spot_open"][first, column])
        inverse_entry = float(arrays["inverse_open"][first, column])
        inverse_notional = slot_capital / spot_entry * inverse_entry
        spot_participation = slot_capital / spot_turnover
        inverse_participation = inverse_notional / inverse_volume
        entry_participation = np.maximum(spot_participation, inverse_participation)
        rates = arrays["funding_total"][active, column].copy()
        rates[0] = arrays["funding_after_open"][first, column]
        sweep_participation = np.abs(inverse_notional * rates) / spot_turnover
        p95_entry = float(np.quantile(entry_participation, 0.95))
        worst_entry = float(np.max(entry_participation))
        p99_sweep = float(np.quantile(sweep_participation, 0.99))
        worst_sweep = float(np.max(sweep_participation))
        passed = (
            p95_entry <= MAX_P95_ENTRY_PARTICIPATION
            and worst_entry <= MAX_WORST_ENTRY_PARTICIPATION
            and p99_sweep <= MAX_P99_SWEEP_PARTICIPATION
            and worst_sweep <= MAX_WORST_SWEEP_PARTICIPATION
        )
        rows.append(
            {
                "symbol": str(symbol_value),
                "observations": int(entry_participation.size),
                "p95_entry_participation": p95_entry,
                "worst_entry_participation": worst_entry,
                "p99_funding_sweep_participation": p99_sweep,
                "worst_funding_sweep_participation": worst_sweep,
                "p95_entry_capacity_at_one_percent_usd": (
                    slot_capital * MAX_P95_ENTRY_PARTICIPATION / p95_entry
                ),
                "passed": passed,
            }
        )
    conservative_total_capacity = min(
        float(row["p95_entry_capacity_at_one_percent_usd"]) for row in rows
    ) * symbols.size
    return {
        "reference_capital": reference_capital,
        "slot_capital": slot_capital,
        "floors": {
            "maximum_p95_entry_participation": MAX_P95_ENTRY_PARTICIPATION,
            "maximum_worst_entry_participation": MAX_WORST_ENTRY_PARTICIPATION,
            "maximum_p99_funding_sweep_participation": MAX_P99_SWEEP_PARTICIPATION,
            "maximum_worst_funding_sweep_participation": MAX_WORST_SWEEP_PARTICIPATION,
        },
        "by_symbol": rows,
        "conservative_total_capacity_at_p95_one_percent_usd": conservative_total_capacity,
        "capacity_screen_passed": all(bool(row["passed"]) for row in rows),
    }


def run(
    funding_root: Path,
    inverse_kline_root: Path,
    spot_kline_root: Path,
    output: Path | None,
) -> dict[str, object]:
    _, symbols, panel, metadata = load_panel(
        funding_root, inverse_kline_root, spot_kline_root
    )
    capacity = evaluate_capacity(symbols=symbols, panel=panel)
    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT_CAPACITY_SCREEN",
        "lineage_id": "M03-LINEAGE-006-INVERSE-COIN-COLLATERAL-CARRY",
        "metadata": metadata,
        "capacity": capacity,
        "liquidity_units": {
            "spot_turnover": "QUOTE_USDT_PER_UTC_DAY",
            "inverse_volume": "QUOTE_USD_PER_UTC_DAY",
        },
        "qualification_status": "BYBIT_DEVELOPMENT_ONLY_NOT_BINANCE_CAPACITY",
        "sealed_files_opened": 0,
        "binance_endpoints_called": 0,
        "b10_validation_policy": "CONSUMED_PROHIBITED_NOT_READ",
        "b10_test_confirmation": "SEALED_UNOPENED",
        "independent_cross_agent_reproduction": "PENDING",
    }
    if output:
        if output.exists():
            raise FileExistsError(f"capacity result already exists: {output}")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--funding-root", type=Path, required=True)
    parser.add_argument("--inverse-kline-root", type=Path, required=True)
    parser.add_argument("--spot-kline-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(
        args.funding_root,
        args.inverse_kline_root,
        args.spot_kline_root,
        args.output,
    )
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
