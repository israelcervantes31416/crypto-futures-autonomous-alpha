"""Fail-closed structural account-risk screen for M03 lineage-005.

This is deliberately not an exchange liquidation engine.  It asks whether the
cash-and-carry mechanism remains solvent under a conservative cross-collateral
envelope before account-specific Binance rules or credentials are authorized.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .lineage_005_carry_replay import REFERENCE_CAPITAL, load_panel


HAIRCUTS = (1.00, 0.95, 0.90, 0.80, 0.50)
MAINTENANCE_RATES = (0.005, 0.01, 0.02, 0.05)
TRANSITION_COST_BPS = 18.0
CORE_MIN_HAIRCUT = 0.80
CORE_MAX_MAINTENANCE_RATE = 0.02
MIN_ACCOUNT_BUFFER = 1.50
MIN_SLOT_BUFFER = 1.00


def _required_panel(panel: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    names = (
        "spot_open",
        "spot_low",
        "perp_open",
        "perp_high",
        "funding_total",
        "funding_after_open",
    )
    missing = [name for name in names if name not in panel]
    if missing:
        raise ValueError(f"account-risk panel missing: {', '.join(missing)}")
    arrays = {name: np.asarray(panel[name], dtype=np.float64) for name in names}
    shapes = {array.shape for array in arrays.values()}
    if len(shapes) != 1:
        raise ValueError("account-risk panel shape mismatch")
    return arrays


def stress_cross_collateral(
    *,
    days: np.ndarray,
    symbols: np.ndarray,
    panel: dict[str, np.ndarray],
    collateral_haircut: float,
    maintenance_rate: float,
    transition_cost_bps: float = TRANSITION_COST_BPS,
) -> dict[str, object]:
    """Stress equal-base pairs with daily spot-low/perpetual-high marks.

    Positive funding is excluded while negative funding is charged before the
    day's stress mark.  Account aggregation includes active sleeves only so
    undeployed cash cannot make early observations look safer.
    """

    arrays = _required_panel(panel)
    days = np.asarray(days, dtype=np.int64)
    symbols = np.asarray(symbols)
    shape = arrays["spot_open"].shape
    if shape != (days.size, symbols.size):
        raise ValueError("days/symbols do not match account-risk panel")
    if not 0.0 < collateral_haircut <= 1.0:
        raise ValueError("collateral haircut must be in (0, 1]")
    if maintenance_rate <= 0.0:
        raise ValueError("maintenance rate must be positive")
    if transition_cost_bps < 0.0:
        raise ValueError("transition cost cannot be negative")

    slot_capital = REFERENCE_CAPITAL / symbols.size
    leg_notional = slot_capital / 2.0
    account_equity = np.zeros(days.size, dtype=np.float64)
    account_maintenance = np.zeros(days.size, dtype=np.float64)
    active_count = np.zeros(days.size, dtype=np.int64)
    symbol_rows: list[dict[str, object]] = []

    for column, symbol_value in enumerate(symbols):
        common = np.logical_and.reduce(
            [np.isfinite(arrays[name][:, column]) for name in arrays]
        )
        finite = np.flatnonzero(common)
        if finite.size < 2:
            raise ValueError(f"insufficient account-risk observations: {symbol_value}")
        first, last = int(finite[0]), int(finite[-1])
        if not np.all(common[first : last + 1]):
            raise ValueError(f"non-contiguous account-risk panel: {symbol_value}")

        spot_entry = float(arrays["spot_open"][first, column])
        perp_entry = float(arrays["perp_open"][first, column])
        hedge_qty = leg_notional / max(spot_entry, perp_entry)
        cash_balance = (
            slot_capital
            - hedge_qty * spot_entry
            - slot_capital * transition_cost_bps / 10_000.0
        )
        minimum_equity = np.inf
        minimum_buffer = np.inf
        minimum_day = first
        conservative_funding_debits = 0.0

        for day in range(first, last):
            spot_low = float(arrays["spot_low"][day, column])
            perp_open = float(arrays["perp_open"][day, column])
            perp_high = float(arrays["perp_high"][day, column])
            if spot_low <= 0.0 or perp_high <= 0.0:
                raise ValueError(f"non-positive stress mark: {symbol_value}")
            if spot_low > float(arrays["spot_open"][day, column]) + 1e-12:
                raise ValueError(f"spot low exceeds open: {symbol_value}")
            if perp_high + 1e-12 < perp_open:
                raise ValueError(f"perpetual high below open: {symbol_value}")

            rate = float(
                arrays["funding_after_open"][day, column]
                if day == first
                else arrays["funding_total"][day, column]
            )
            funding_pnl = hedge_qty * perp_open * rate
            debit = min(funding_pnl, 0.0)
            cash_balance += debit
            conservative_funding_debits -= debit

            equity = (
                cash_balance
                + collateral_haircut * hedge_qty * spot_low
                + hedge_qty * (perp_entry - perp_high)
            )
            maintenance = maintenance_rate * hedge_qty * perp_high
            buffer = equity / maintenance
            account_equity[day] += equity
            account_maintenance[day] += maintenance
            active_count[day] += 1
            if buffer < minimum_buffer:
                minimum_buffer = buffer
                minimum_equity = equity
                minimum_day = day

        symbol_rows.append(
            {
                "symbol": str(symbol_value),
                "minimum_equity": float(minimum_equity),
                "minimum_maintenance_buffer": float(minimum_buffer),
                "minimum_day_ms": int(days[minimum_day]),
                "conservative_funding_debits": float(conservative_funding_debits),
            }
        )

    active_days = active_count > 0
    if not np.any(active_days):
        raise ValueError("account-risk panel has no active days")
    portfolio_buffer = np.full(days.size, np.inf, dtype=np.float64)
    portfolio_buffer[active_days] = (
        account_equity[active_days] / account_maintenance[active_days]
    )
    worst_day = int(np.argmin(portfolio_buffer))
    minimum_account_buffer = float(portfolio_buffer[worst_day])
    minimum_slot_buffer = min(
        float(row["minimum_maintenance_buffer"]) for row in symbol_rows
    )
    minimum_slot_equity = min(float(row["minimum_equity"]) for row in symbol_rows)
    passed = (
        minimum_account_buffer >= MIN_ACCOUNT_BUFFER
        and minimum_slot_buffer >= MIN_SLOT_BUFFER
        and minimum_slot_equity > 0.0
    )
    return {
        "collateral_haircut": collateral_haircut,
        "maintenance_rate": maintenance_rate,
        "minimum_account_maintenance_buffer": minimum_account_buffer,
        "minimum_account_day_ms": int(days[worst_day]),
        "minimum_account_equity": float(account_equity[worst_day]),
        "minimum_account_maintenance": float(account_maintenance[worst_day]),
        "minimum_slot_maintenance_buffer": minimum_slot_buffer,
        "minimum_slot_equity": minimum_slot_equity,
        "active_symbols_at_account_minimum": int(active_count[worst_day]),
        "by_symbol": symbol_rows,
        "passed": passed,
    }


def run(
    funding_root: Path, kline_root: Path, output: Path | None
) -> dict[str, object]:
    days, symbols, panel, metadata = load_panel(funding_root, kline_root)
    grid: list[dict[str, object]] = []
    for haircut in HAIRCUTS:
        for maintenance_rate in MAINTENANCE_RATES:
            row = stress_cross_collateral(
                days=days,
                symbols=symbols,
                panel=panel,
                collateral_haircut=haircut,
                maintenance_rate=maintenance_rate,
            )
            row["core_envelope"] = (
                haircut >= CORE_MIN_HAIRCUT
                and maintenance_rate <= CORE_MAX_MAINTENANCE_RATE
            )
            grid.append(row)

    core = [row for row in grid if row["core_envelope"]]
    structural_passed = bool(core) and all(bool(row["passed"]) for row in core)
    worst_core = min(
        core, key=lambda row: float(row["minimum_account_maintenance_buffer"])
    )
    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT_ACCOUNT_RISK_SCREEN",
        "lineage_id": "M03-LINEAGE-005-UNCONDITIONAL-CASH-CARRY",
        "architecture": "GENERIC_CROSS_PRODUCT_PORTFOLIO_MARGIN_ENVELOPE",
        "metadata": metadata,
        "predeclared_grid": {
            "collateral_haircuts": list(HAIRCUTS),
            "maintenance_rates": list(MAINTENANCE_RATES),
            "core_minimum_haircut": CORE_MIN_HAIRCUT,
            "core_maximum_maintenance_rate": CORE_MAX_MAINTENANCE_RATE,
            "minimum_account_buffer": MIN_ACCOUNT_BUFFER,
            "minimum_slot_buffer": MIN_SLOT_BUFFER,
            "transition_cost_bps": TRANSITION_COST_BPS,
        },
        "stress_contract": [
            "EQUAL_BASE_SPOT_LONG_PERPETUAL_SHORT",
            "DAILY_SPOT_LOW_AND_PERPETUAL_HIGH_JOINT_EXTREMA",
            "POSITIVE_FUNDING_EXCLUDED",
            "NEGATIVE_FUNDING_CHARGED_BEFORE_STRESS_MARK",
            "INACTIVE_CAPITAL_EXCLUDED_FROM_ACCOUNT_BUFFER",
        ],
        "grid": grid,
        "worst_core_case": worst_core,
        "structural_screen_passed": structural_passed,
        "deployment_qualified": False,
        "architecture_decision": (
            "PORTFOLIO_MARGIN_CONDITIONALLY_VIABLE"
            if structural_passed
            else "PORTFOLIO_MARGIN_STRUCTURALLY_REJECTED"
        ),
        "qualification_status": (
            "NOT_QUALIFIED_ACCOUNT_SPECIFIC_RULES_EVENT_TIME_AND_BINANCE_REPLICATION_REQUIRED"
        ),
        "inverse_coin_m_status": "NOT_COMPARED_CLEAN_INVERSE_DATA_AND_CONTRACT_REQUIRED",
        "official_documentation_reviewed": [
            "https://developers.binance.com/en/docs/products/derivatives-trading-portfolio-margin/general-info",
            "https://developers.binance.com/en/docs/products/derivatives-trading-portfolio-margin/quick-start",
            "https://developers.binance.com/en/docs/catalog",
        ],
        "account_specific_endpoint_use": "PROHIBITED_NOT_CALLED",
        "sealed_files_opened": 0,
        "b10_validation_policy": "CONSUMED_PROHIBITED_NOT_READ",
        "b10_test_confirmation": "SEALED_UNOPENED",
        "independent_cross_agent_reproduction": "PENDING",
    }
    if output:
        if output.exists():
            raise FileExistsError(f"account-risk output already exists: {output}")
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
    parser.add_argument("--kline-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.funding_root, args.kline_root, args.output)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
