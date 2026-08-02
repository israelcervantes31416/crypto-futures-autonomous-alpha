"""Predeclared Binance capacity and inverse-liquidation screen."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .lineage_005_carry_replay import REFERENCE_CAPITAL
from .lineage_006_binance_replay import load_panel
from .lineage_006_capacity import evaluate_capacity


CONTRACT_FACE_USD = {
    "BTCUSD_PERP": 100.0,
    "ETHUSD_PERP": 10.0,
    "XRPUSD_PERP": 10.0,
}
MAINTENANCE_RATE = 0.05
MINIMUM_LIQUIDATION_TO_OBSERVED_HIGH = 2.0
TRANSITION_COST_BPS = 18.0


def evaluate_operability(
    *, days: np.ndarray, symbols: np.ndarray, panel: dict[str, np.ndarray]
) -> dict[str, object]:
    days = np.asarray(days, dtype=np.int64)
    symbols = np.asarray(symbols)
    required = (
        "spot_open",
        "spot_turnover_usd",
        "inverse_open",
        "inverse_high",
        "inverse_contract_volume",
        "inverse_base_volume",
        "funding_total",
        "funding_after_open",
    )
    arrays = {name: np.asarray(panel[name], dtype=np.float64) for name in required}
    if any(array.shape != (days.size, symbols.size) for array in arrays.values()):
        raise ValueError("Binance operability panel shape mismatch")

    inverse_volume_usd = np.empty_like(arrays["inverse_contract_volume"])
    face_validation: list[dict[str, object]] = []
    liquidation_rows: list[dict[str, object]] = []
    slot_capital = REFERENCE_CAPITAL / symbols.size
    for column, symbol_value in enumerate(symbols):
        symbol = str(symbol_value)
        face = CONTRACT_FACE_USD.get(symbol)
        if face is None:
            raise ValueError(f"missing fixed contract face: {symbol}")
        contract_notional = arrays["inverse_contract_volume"][:, column] * face
        inverse_volume_usd[:, column] = contract_notional
        implied_vwap_to_open = contract_notional / (
            arrays["inverse_base_volume"][:, column]
            * arrays["inverse_open"][:, column]
        )
        p01 = float(np.quantile(implied_vwap_to_open, 0.01))
        median = float(np.median(implied_vwap_to_open))
        p99 = float(np.quantile(implied_vwap_to_open, 0.99))
        face_passed = p01 >= 0.5 and p99 <= 2.0
        face_validation.append(
            {
                "symbol": symbol,
                "contract_face_usd": face,
                "implied_vwap_to_open_p01": p01,
                "implied_vwap_to_open_median": median,
                "implied_vwap_to_open_p99": p99,
                "passed": face_passed,
            }
        )

        spot_entry = float(arrays["spot_open"][0, column])
        inverse_entry = float(arrays["inverse_open"][0, column])
        initial_coin = slot_capital / spot_entry
        inverse_notional = initial_coin * inverse_entry
        coin_balance = initial_coin - (
            slot_capital * TRANSITION_COST_BPS / 10_000.0 / spot_entry
        )
        minimum_ratio = np.inf
        minimum_equity = np.inf
        minimum_day = 0
        minimum_liquidation_price = np.inf
        for row in range(days.size - 1):
            inverse_open = float(arrays["inverse_open"][row, column])
            rate = float(
                arrays["funding_after_open"][row, column]
                if row == 0
                else arrays["funding_total"][row, column]
            )
            coin_balance += min(inverse_notional / inverse_open * rate, 0.0)
            depletion = inverse_notional / inverse_entry - coin_balance
            liquidation_price = (
                np.inf
                if depletion <= 0.0
                else (1.0 - MAINTENANCE_RATE) * inverse_notional / depletion
            )
            high = float(arrays["inverse_high"][row, column])
            ratio = liquidation_price / high
            equity_at_high = coin_balance + inverse_notional * (
                1.0 / high - 1.0 / inverse_entry
            )
            if ratio < minimum_ratio:
                minimum_ratio = ratio
                minimum_equity = equity_at_high
                minimum_day = row
                minimum_liquidation_price = liquidation_price
        passed = (
            minimum_ratio >= MINIMUM_LIQUIDATION_TO_OBSERVED_HIGH
            and minimum_equity > 0.0
        )
        liquidation_rows.append(
            {
                "symbol": symbol,
                "maintenance_rate": MAINTENANCE_RATE,
                "minimum_liquidation_to_observed_high": float(minimum_ratio),
                "minimum_observed_high_coin_equity": float(minimum_equity),
                "minimum_day_ms": int(days[minimum_day]),
                "liquidation_price_on_minimum_day": float(minimum_liquidation_price),
                "passed": passed,
            }
        )

    capacity_panel = dict(panel)
    capacity_panel["inverse_volume_usd"] = inverse_volume_usd
    capacity = evaluate_capacity(symbols=symbols, panel=capacity_panel)
    face_passed = all(bool(row["passed"]) for row in face_validation)
    liquidation_passed = all(bool(row["passed"]) for row in liquidation_rows)
    return {
        "reference_capital": REFERENCE_CAPITAL,
        "face_value_validation": face_validation,
        "capacity": capacity,
        "liquidation_contract": {
            "maintenance_rate": MAINTENANCE_RATE,
            "minimum_liquidation_to_observed_high": MINIMUM_LIQUIDATION_TO_OBSERVED_HIGH,
            "positive_funding_excluded": True,
            "negative_funding_debits_accumulated": True,
            "entry_transition_cost_bps": TRANSITION_COST_BPS,
        },
        "liquidation_by_symbol": liquidation_rows,
        "face_value_screen_passed": face_passed,
        "capacity_screen_passed": bool(capacity["capacity_screen_passed"]),
        "liquidation_screen_passed": liquidation_passed,
        "operability_screen_passed": (
            face_passed
            and bool(capacity["capacity_screen_passed"])
            and liquidation_passed
        ),
    }


def run(static_root: Path, funding_root: Path, output: Path | None) -> dict[str, object]:
    days, symbols, panel, metadata = load_panel(static_root, funding_root)
    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT_TARGET_VENUE_OPERABILITY",
        "lineage_id": "M03-LINEAGE-006-INVERSE-COIN-COLLATERAL-CARRY",
        "metadata": metadata,
        "operability": evaluate_operability(days=days, symbols=symbols, panel=panel),
        "immutable_economic_result_sha256": "1ca77f0bc19ab8ebc5aac120c20236283a85cacaddba869abd1e8b688606a095",
        "immutable_economic_status": "NO_PASS_THREE_POSITIVE_YEARS_FLOOR",
        "qualification_status": "NOT_QUALIFIED_ECONOMIC_FLOOR_FAILED",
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
            raise FileExistsError(f"Binance operability result exists: {output}")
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
    args = parser.parse_args()
    print(json.dumps(run(args.static_root, args.funding_root, args.output), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
