"""Frozen economic evaluator for a future authorized 2025 SELECTION.

This module is deliberately data-source agnostic. A future sealed-data adapter
must deliver the declared arrays plus at least 28 complete warmup days; the
candidate starts flat at ``score_start_row`` and only post-boundary PnL is scored.
"""

from __future__ import annotations

import numpy as np

from .lineage_006_binance_operability import CONTRACT_FACE_USD, evaluate_operability
from .lineage_006_inverse_carry import (
    CORE_MAX_MAINTENANCE_RATE,
    MAINTENANCE_RATES,
    stress_inverse_margin,
)
from .lineage_007_funding_hysteresis import simulate_hysteresis


MAX_SELECTION_DRAWDOWN_FRACTION = 0.05
MIN_POSITIVE_QUARTERS = 3
MIN_ACTIVE_DAYS_PER_SYMBOL = 90
MIN_TOTAL_ACTIVE_SYMBOL_DAYS = 270


def evaluate_selection(
    *,
    days: np.ndarray,
    symbols: np.ndarray,
    panel: dict[str, np.ndarray],
    score_start_row: int,
) -> dict[str, object]:
    days = np.asarray(days, dtype=np.int64)
    symbols = np.asarray(symbols)
    score_end_row = days.size - 1
    if score_start_row < 28 or score_end_row - score_start_row < 365:
        raise ValueError("SELECTION requires causal warmup, full year and exit boundary")
    common = {
        "days": days,
        "symbols": symbols,
        "panel": panel,
        "score_start_row": score_start_row,
        "score_end_row": score_end_row,
    }
    baseline, _ = simulate_hysteresis(
        **common, transition_cost_bps=18.0, funding_sweep_cost_bps=25.0
    )
    adverse, _ = simulate_hysteresis(
        **common, transition_cost_bps=25.0, funding_sweep_cost_bps=50.0
    )
    inverted, _ = simulate_hysteresis(
        **common,
        transition_cost_bps=18.0,
        funding_sweep_cost_bps=25.0,
        funding_multiplier=-1.0,
    )
    zero, _ = simulate_hysteresis(
        **common,
        transition_cost_bps=18.0,
        funding_sweep_cost_bps=25.0,
        funding_multiplier=0.0,
    )
    scored_days = days[score_start_row:score_end_row]
    scored_panel = {
        name: np.asarray(values)[score_start_row:score_end_row]
        for name, values in panel.items()
    }
    risk_grid = [
        stress_inverse_margin(
            days=scored_days,
            symbols=symbols,
            panel=scored_panel,
            maintenance_rate=rate,
        )
        for rate in MAINTENANCE_RATES
    ]
    margin_passed = all(
        bool(row["passed"])
        for row in risk_grid
        if float(row["maintenance_rate"]) <= CORE_MAX_MAINTENANCE_RATE
    )
    operability = evaluate_operability(
        days=scored_days, symbols=symbols, panel=scored_panel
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
        and int(metrics["positive_quarters"]) >= MIN_POSITIVE_QUARTERS
        and float(metrics["leave_best_symbol_pnl"]) > 0.0
        and float(metrics["leave_best_month_pnl"]) > 0.0
        and metrics["max_single_symbol_share"] is not None
        and float(metrics["max_single_symbol_share"]) <= 0.60
        and float(metrics["max_drawdown_fraction"]) <= MAX_SELECTION_DRAWDOWN_FRACTION
        and float(inverted["metrics"]["net_pnl"]) < 0.0
        and float(zero["metrics"]["net_pnl"]) < 0.0
    )
    passed = (
        economic_passed
        and activity_passed
        and margin_passed
        and bool(operability["operability_screen_passed"])
    )
    return {
        "schema_version": "1.0",
        "phase": "SELECTION_2025_FROZEN_EVALUATOR",
        "lineage_id": "M03-LINEAGE-007-CAUSAL-FUNDING-HYSTERESIS",
        "score_start_row": score_start_row,
        "score_start_ms": int(days[score_start_row]),
        "score_end_ms_exclusive": int(days[score_end_row]),
        "symbols": symbols.tolist(),
        "contract_face_usd": CONTRACT_FACE_USD,
        "floors": {
            "maximum_drawdown_fraction": MAX_SELECTION_DRAWDOWN_FRACTION,
            "minimum_positive_quarters": MIN_POSITIVE_QUARTERS,
            "minimum_active_days_per_symbol": MIN_ACTIVE_DAYS_PER_SYMBOL,
            "minimum_total_active_symbol_days": MIN_TOTAL_ACTIVE_SYMBOL_DAYS,
            "positive_chronological_halves": 2,
            "maximum_single_symbol_share": 0.60,
        },
        "baseline": baseline,
        "adverse_cost": adverse,
        "controls": {"funding_sign_inverted": inverted, "funding_zero_basis_only": zero},
        "risk_grid": risk_grid,
        "operability": operability,
        "economic_screen_passed": economic_passed,
        "activity_screen_passed": activity_passed,
        "structural_margin_screen_passed": margin_passed,
        "selection_passed": passed,
        "sealed_files_opened": 1,
        "independent_cross_agent_reproduction": "PENDING",
    }
