"""Causal funding-regime hysteresis for inverse coin-collateral carry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .lineage_005_carry_replay import REFERENCE_CAPITAL, _sha256
from .lineage_006_binance_replay import load_panel
from .lineage_006_inverse_carry import (
    CORE_MAX_MAINTENANCE_RATE,
    MAINTENANCE_RATES,
    stress_inverse_margin,
)
from .portfolio import _path_metrics


LOOKBACK_DAYS = 28
ENTRY_TRAILING_FUNDING = 0.0072
EXIT_TRAILING_FUNDING = 0.0036
MIN_ACTIVE_DAYS_PER_SYMBOL = 365
MIN_TOTAL_ACTIVE_SYMBOL_DAYS = 1095
DEVELOPMENT_START_MS = 1_609_459_200_000


def _validate_panel(
    days: np.ndarray, symbols: np.ndarray, panel: dict[str, np.ndarray]
) -> dict[str, np.ndarray]:
    required = (
        "spot_open",
        "inverse_open",
        "funding_total",
        "funding_after_open",
    )
    arrays = {name: np.asarray(panel[name], dtype=np.float64) for name in required}
    if any(array.shape != (days.size, symbols.size) for array in arrays.values()):
        raise ValueError("Lineage-007 panel shape mismatch")
    if any(np.any(~np.isfinite(array)) for array in arrays.values()):
        raise ValueError("Lineage-007 panel contains missing values")
    return arrays


def simulate_hysteresis(
    *,
    days: np.ndarray,
    symbols: np.ndarray,
    panel: dict[str, np.ndarray],
    transition_cost_bps: float,
    funding_sweep_cost_bps: float,
    funding_multiplier: float = 1.0,
    lookback_days: int = LOOKBACK_DAYS,
    entry_trailing_funding: float = ENTRY_TRAILING_FUNDING,
    exit_trailing_funding: float = EXIT_TRAILING_FUNDING,
    signal_delay_days: int = 0,
    score_start_row: int = 0,
    score_end_row: int | None = None,
) -> tuple[dict[str, object], dict[str, np.ndarray]]:
    days = np.asarray(days, dtype=np.int64)
    symbols = np.asarray(symbols)
    arrays = _validate_panel(days, symbols, panel)
    if transition_cost_bps < 0.0 or funding_sweep_cost_bps < 0.0:
        raise ValueError("Lineage-007 costs cannot be negative")
    if lookback_days <= 0 or signal_delay_days < 0:
        raise ValueError("Lineage-007 signal window is invalid")
    if not 0 <= score_start_row < days.size - 1:
        raise ValueError("Lineage-007 score start is invalid")
    if score_start_row and score_start_row < lookback_days + signal_delay_days:
        raise ValueError("Lineage-007 score start lacks causal warmup")
    if not entry_trailing_funding > exit_trailing_funding >= 0.0:
        raise ValueError("Lineage-007 hysteresis thresholds are invalid")
    if score_end_row is not None and not score_start_row < score_end_row < days.size:
        raise ValueError("Lineage-007 score end boundary is invalid")
    loop_stop = score_end_row if score_end_row is not None else days.size - 1
    metric_stop = score_end_row if score_end_row is not None else days.size
    shape = (days.size, symbols.size)
    slot_capital = REFERENCE_CAPITAL / symbols.size
    mark_component = np.zeros(shape, dtype=np.float64)
    funding_component = np.zeros(shape, dtype=np.float64)
    sweep_cost_component = np.zeros(shape, dtype=np.float64)
    transition_component = np.zeros(shape, dtype=np.float64)
    active_matrix = np.zeros(shape, dtype=np.bool_)
    trailing_matrix = np.full(shape, np.nan, dtype=np.float64)
    entries = np.zeros(symbols.size, dtype=np.int64)
    exits = np.zeros(symbols.size, dtype=np.int64)

    for column in range(symbols.size):
        active = False
        coin_qty = 0.0
        inverse_notional = 0.0
        inverse_entry = 0.0
        for row in range(score_start_row, loop_stop):
            signal_end = row - signal_delay_days
            if signal_end < lookback_days:
                continue
            trailing = float(
                np.sum(
                    arrays["funding_total"][
                        signal_end - lookback_days : signal_end, column
                    ]
                )
            )
            trailing_matrix[row, column] = trailing
            entered_today = False
            if not active and trailing > entry_trailing_funding:
                spot_entry = float(arrays["spot_open"][row, column])
                inverse_entry = float(arrays["inverse_open"][row, column])
                coin_qty = slot_capital / spot_entry
                inverse_notional = coin_qty * inverse_entry
                transition_component[row, column] -= (
                    slot_capital * transition_cost_bps / 10_000.0
                )
                entries[column] += 1
                active = True
                entered_today = True
            elif active and trailing <= exit_trailing_funding:
                transition_component[row, column] -= (
                    slot_capital * transition_cost_bps / 10_000.0
                )
                exits[column] += 1
                active = False

            if not active:
                continue
            active_matrix[row, column] = True
            spot_now = float(arrays["spot_open"][row, column])
            spot_next = float(arrays["spot_open"][row + 1, column])
            inverse_now = float(arrays["inverse_open"][row, column])
            inverse_next = float(arrays["inverse_open"][row + 1, column])
            coin_now = coin_qty + inverse_notional * (
                1.0 / inverse_now - 1.0 / inverse_entry
            )
            coin_next = coin_qty + inverse_notional * (
                1.0 / inverse_next - 1.0 / inverse_entry
            )
            mark_component[row, column] = coin_next * spot_next - coin_now * spot_now
            rate = float(
                arrays["funding_after_open"][row, column]
                if entered_today
                else arrays["funding_total"][row, column]
            )
            funding_cash = funding_multiplier * inverse_notional * rate
            funding_component[row, column] = funding_cash
            sweep_cost_component[row, column] -= (
                abs(funding_cash) * funding_sweep_cost_bps / 10_000.0
            )

        if active:
            exit_row = score_end_row - 1 if score_end_row is not None else days.size - 1
            transition_component[exit_row, column] -= (
                slot_capital * transition_cost_bps / 10_000.0
            )
            exits[column] += 1

    net_matrix = (
        mark_component
        + funding_component
        + sweep_cost_component
        + transition_component
    )
    daily = np.sum(net_matrix, axis=1)
    by_symbol = np.sum(net_matrix, axis=0)
    metrics = _path_metrics(
        daily[score_start_row:metric_stop],
        days[score_start_row:metric_stop],
        REFERENCE_CAPITAL,
        {str(symbol): float(value) for symbol, value in zip(symbols, by_symbol)},
    )
    active_by_symbol = np.count_nonzero(active_matrix, axis=0)
    totals = {
        "coin_and_inverse_mark_pnl": float(np.sum(mark_component)),
        "funding_pnl": float(np.sum(funding_component)),
        "funding_sweep_cost_pnl": float(-np.sum(sweep_cost_component)),
        "transition_cost_pnl": float(-np.sum(transition_component)),
        "net_pnl": float(np.sum(net_matrix)),
    }
    if not np.isclose(
        totals["coin_and_inverse_mark_pnl"]
        + totals["funding_pnl"]
        - totals["funding_sweep_cost_pnl"]
        - totals["transition_cost_pnl"],
        totals["net_pnl"],
        atol=1e-8,
    ):
        raise AssertionError("Lineage-007 ledger does not reconcile")
    activity = {
        "active_symbol_days": int(np.sum(active_by_symbol)),
        "active_days_by_symbol": {
            str(symbol): int(value) for symbol, value in zip(symbols, active_by_symbol)
        },
        "entries_by_symbol": {
            str(symbol): int(value) for symbol, value in zip(symbols, entries)
        },
        "exits_by_symbol": {
            str(symbol): int(value) for symbol, value in zip(symbols, exits)
        },
    }
    ledger = {
        "day_ms": np.repeat(days[score_start_row:metric_stop], symbols.size),
        "symbol": np.tile(symbols, metric_stop - score_start_row),
        "active": active_matrix[score_start_row:metric_stop].reshape(-1),
        "trailing_funding_28d": trailing_matrix[score_start_row:metric_stop].reshape(-1),
        "coin_and_inverse_mark_pnl": mark_component[score_start_row:metric_stop].reshape(-1),
        "funding_pnl": funding_component[score_start_row:metric_stop].reshape(-1),
        "funding_sweep_cost_pnl": sweep_cost_component[score_start_row:metric_stop].reshape(-1),
        "transition_cost_pnl": transition_component[score_start_row:metric_stop].reshape(-1),
        "net_pnl": net_matrix[score_start_row:metric_stop].reshape(-1),
    }
    return {"metrics": metrics, "components": totals, "activity": activity}, ledger


def run(
    static_root: Path,
    funding_root: Path,
    output: Path | None,
    ledger_output: Path | None,
) -> dict[str, object]:
    days, symbols, panel, metadata = load_panel(
        static_root, funding_root, replay_start_ms=DEVELOPMENT_START_MS
    )
    baseline, ledger = simulate_hysteresis(
        days=days,
        symbols=symbols,
        panel=panel,
        transition_cost_bps=18.0,
        funding_sweep_cost_bps=25.0,
    )
    adverse, _ = simulate_hysteresis(
        days=days,
        symbols=symbols,
        panel=panel,
        transition_cost_bps=25.0,
        funding_sweep_cost_bps=50.0,
    )
    inverted, _ = simulate_hysteresis(
        days=days,
        symbols=symbols,
        panel=panel,
        transition_cost_bps=18.0,
        funding_sweep_cost_bps=25.0,
        funding_multiplier=-1.0,
    )
    zero, _ = simulate_hysteresis(
        days=days,
        symbols=symbols,
        panel=panel,
        transition_cost_bps=18.0,
        funding_sweep_cost_bps=25.0,
        funding_multiplier=0.0,
    )
    risk_grid = [
        stress_inverse_margin(
            days=days,
            symbols=symbols,
            panel=panel,
            maintenance_rate=rate,
        )
        for rate in MAINTENANCE_RATES
    ]
    risk_passed = all(
        bool(row["passed"])
        for row in risk_grid
        if float(row["maintenance_rate"]) <= CORE_MAX_MAINTENANCE_RATE
    )
    metrics = baseline["metrics"]
    active_by_symbol = baseline["activity"]["active_days_by_symbol"]
    activity_passed = (
        int(baseline["activity"]["active_symbol_days"])
        >= MIN_TOTAL_ACTIVE_SYMBOL_DAYS
        and all(
            int(active_by_symbol[str(symbol)]) >= MIN_ACTIVE_DAYS_PER_SYMBOL
            for symbol in symbols
        )
    )
    economic_passed = (
        float(metrics["net_pnl"]) > 0.0
        and float(adverse["metrics"]["net_pnl"]) > 0.0
        and int(metrics["positive_chronological_halves"]) == 2
        and int(metrics["positive_years"]) >= 3
        and float(metrics["leave_best_symbol_pnl"]) > 0.0
        and float(metrics["leave_best_month_pnl"]) > 0.0
        and metrics["max_single_symbol_share"] is not None
        and float(metrics["max_single_symbol_share"]) <= 0.60
        and float(inverted["metrics"]["net_pnl"]) < 0.0
    )
    ledger_record = {
        "path": None,
        "sha256": None,
        "rows": int(ledger["net_pnl"].size),
        "reconciled": True,
        "versioned": False,
    }
    if ledger_output:
        if ledger_output.exists():
            raise FileExistsError(f"Lineage-007 ledger exists: {ledger_output}")
        ledger_output.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(ledger_output, **ledger)
        if not np.isclose(float(np.sum(ledger["net_pnl"])), baseline["components"]["net_pnl"]):
            raise AssertionError("persisted Lineage-007 ledger does not reconcile")
        ledger_record.update({"path": str(ledger_output), "sha256": _sha256(ledger_output)})
    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT_CAUSAL_FUNDING_HYSTERESIS",
        "lineage_id": "M03-LINEAGE-007-CAUSAL-FUNDING-HYSTERESIS",
        "parent_lineage_006_status": "IMMUTABLE_NO_PASS_NOT_RETUNED",
        "parameters_optimized": False,
        "symbols_selected_by_performance": False,
        "symbols": symbols.tolist(),
        "metadata": metadata,
        "signal_contract": {
            "lookback_complete_days": LOOKBACK_DAYS,
            "entry_trailing_funding": ENTRY_TRAILING_FUNDING,
            "exit_trailing_funding": EXIT_TRAILING_FUNDING,
            "current_day_funding_available_to_signal": False,
            "capital_redistributed_when_flat": False,
        },
        "cost_contract": {
            "baseline_transition_bps_per_side": 18.0,
            "adverse_transition_bps_per_side": 25.0,
            "baseline_funding_sweep_bps": 25.0,
            "adverse_funding_sweep_bps": 50.0,
        },
        "baseline": baseline,
        "adverse_cost": adverse,
        "controls": {"funding_sign_inverted": inverted, "funding_zero_basis_only": zero},
        "risk_grid_conservative_always_on": risk_grid,
        "activity_screen_passed": activity_passed,
        "economic_screen_passed": economic_passed,
        "structural_margin_screen_passed": risk_passed,
        "development_screen_passed": economic_passed and activity_passed and risk_passed,
        "ledger": ledger_record,
        "qualification_status": "NOT_QUALIFIED_REQUIRES_FREEZE_REVIEW_AND_CLEAN_2025_SELECTION",
        "sealed_files_opened": 0,
        "credentials_used": False,
        "account_endpoints_used": False,
        "order_endpoints_used": False,
        "mainnet_execution_used": False,
        "b10_test_confirmation": "SEALED_UNOPENED",
        "independent_cross_agent_reproduction": "PENDING",
    }
    if output:
        if output.exists():
            raise FileExistsError(f"Lineage-007 result exists: {output}")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--static-root", type=Path, required=True)
    parser.add_argument("--funding-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--ledger-output", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            run(args.static_root, args.funding_root, args.output, args.ledger_output),
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
