"""Inverse coin-collateral carry replay and structural margin screen."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .lineage_005_carry_replay import (
    DAY_MS,
    REFERENCE_CAPITAL,
    _sha256,
    _validate_manifest,
)
from .portfolio import _path_metrics


EXPECTED_FUNDING_MANIFEST_SHA256 = "d35ff86bffac89fd2933cb212bbdc8ba854b7a5c27c0df8cbc9d5328fd209ac3"
EXPECTED_INVERSE_KLINE_MANIFEST_SHA256 = "24ae7c10af1b8aa82cd06282953b53f382453fb89c576a848afc3fa8706976a1"
EXPECTED_SPOT_KLINE_MANIFEST_SHA256 = "7cc536b76ad324133ba3d018d3678ad5b7296e17ef5847ac0018b49fbc65bb48"
EXPECTED_SYMBOLS = ("BTCUSD", "ETHUSD", "XRPUSD")
MAINTENANCE_RATES = (0.005, 0.01, 0.02, 0.05)
CORE_MAX_MAINTENANCE_RATE = 0.02
MIN_MAINTENANCE_BUFFER = 1.50


def load_panel(
    funding_root: Path, inverse_kline_root: Path, spot_kline_root: Path
) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray], dict[str, object]]:
    funding_path = funding_root / "manifest.json"
    inverse_path = inverse_kline_root / "manifest.json"
    spot_path = spot_kline_root / "manifest.json"
    funding_manifest = _validate_manifest(
        funding_path, EXPECTED_FUNDING_MANIFEST_SHA256
    )
    inverse_manifest = _validate_manifest(
        inverse_path, EXPECTED_INVERSE_KLINE_MANIFEST_SHA256
    )
    spot_manifest = _validate_manifest(spot_path, EXPECTED_SPOT_KLINE_MANIFEST_SHA256)
    manifests = (funding_manifest, inverse_manifest, spot_manifest)
    periods = {tuple(int(value) for value in row["requested_period_ms"]) for row in manifests}
    if len(periods) != 1:
        raise ValueError("inverse lineage periods differ")
    if tuple(funding_manifest["symbols"]) != EXPECTED_SYMBOLS:
        raise ValueError("inverse funding universe drift")
    if tuple(inverse_manifest["symbols"]) != EXPECTED_SYMBOLS:
        raise ValueError("inverse kline universe drift")
    if funding_manifest.get("category") != "inverse":
        raise ValueError("funding manifest is not inverse")
    if inverse_manifest.get("categories") != ["inverse"]:
        raise ValueError("kline manifest is not inverse-only")

    start_ms, end_ms = next(iter(periods))
    days = np.arange(start_ms, end_ms, DAY_MS, dtype=np.int64)
    symbols = np.asarray(EXPECTED_SYMBOLS)
    shape = (days.size, symbols.size)
    panel = {
        name: np.full(shape, np.nan, dtype=np.float64)
        for name in (
            "spot_open",
            "spot_turnover_usd",
            "inverse_open",
            "inverse_high",
            "inverse_volume_usd",
            "funding_total",
            "funding_after_open",
        )
    }
    day_to_row = {int(day): row for row, day in enumerate(days)}
    funding_artifacts = {
        str(row["symbol"]): row for row in funding_manifest["artifacts"]
    }
    inverse_artifacts = {
        str(row["symbol"]): row for row in inverse_manifest["artifacts"]
    }
    spot_artifacts = {
        str(row["symbol"]): row
        for row in spot_manifest["artifacts"]
        if row["category"] == "spot"
    }
    coverage: dict[str, object] = {}

    for column, symbol_value in enumerate(symbols):
        symbol = str(symbol_value)
        spot_symbol = f"{symbol[:-3]}USDT"
        for artifact, root, open_key, high_key, liquidity_key, source_key in (
            (
                inverse_artifacts[symbol],
                inverse_kline_root,
                "inverse_open",
                "inverse_high",
                "inverse_volume_usd",
                "volume",
            ),
            (
                spot_artifacts[spot_symbol],
                spot_kline_root,
                "spot_open",
                None,
                "spot_turnover_usd",
                "turnover",
            ),
        ):
            artifact_path = root / artifact["relative_path"]
            if _sha256(artifact_path) != artifact["sha256"]:
                raise ValueError(f"inverse lineage kline checksum mismatch: {symbol}")
            with np.load(artifact_path, allow_pickle=False) as source:
                timestamps = source["open_time_ms"]
                opens = source["open"]
                highs = source["high"] if high_key else None
                liquidity = source[source_key]
            for source_row, timestamp_value in enumerate(timestamps):
                row = day_to_row.get(int(timestamp_value))
                if row is None:
                    continue
                panel[open_key][row, column] = float(opens[source_row])
                panel[liquidity_key][row, column] = float(liquidity[source_row])
                if high_key:
                    panel[high_key][row, column] = float(highs[source_row])

        funding_artifact = funding_artifacts[symbol]
        artifact_path = funding_root / funding_artifact["relative_path"]
        if _sha256(artifact_path) != funding_artifact["sha256"]:
            raise ValueError(f"inverse funding checksum mismatch: {symbol}")
        totals: dict[int, float] = {}
        after_open: dict[int, float] = {}
        with np.load(artifact_path, allow_pickle=False) as source:
            timestamps = source["timestamp_ms"]
            rates = source["funding_rate"]
        for timestamp_value, rate_value in zip(timestamps, rates):
            timestamp = int(timestamp_value)
            day = timestamp // DAY_MS * DAY_MS
            if day not in day_to_row:
                continue
            rate = float(rate_value)
            totals[day] = totals.get(day, 0.0) + rate
            if timestamp > day:
                after_open[day] = after_open.get(day, 0.0) + rate
        for day, value in totals.items():
            row = day_to_row[day]
            panel["funding_total"][row, column] = value
            panel["funding_after_open"][row, column] = after_open.get(day, 0.0)

        common = np.logical_and.reduce(
            [np.isfinite(panel[name][:, column]) for name in panel]
        )
        finite = np.flatnonzero(common)
        if finite.size < 2:
            raise ValueError(f"insufficient inverse common observations: {symbol}")
        if not np.all(common[finite[0] : finite[-1] + 1]):
            raise ValueError(f"non-contiguous inverse panel: {symbol}")
        coverage[symbol] = {
            "spot_symbol": spot_symbol,
            "common_days": int(finite.size),
            "first_day_ms": int(days[finite[0]]),
            "last_day_ms": int(days[finite[-1]]),
        }

    metadata = {
        "funding_manifest_sha256": _sha256(funding_path),
        "inverse_kline_manifest_sha256": _sha256(inverse_path),
        "spot_kline_manifest_sha256": _sha256(spot_path),
        "period_ms": [start_ms, end_ms],
        "coverage": coverage,
    }
    return days, symbols, panel, metadata


def _validate_panel(
    days: np.ndarray, symbols: np.ndarray, panel: dict[str, np.ndarray]
) -> dict[str, np.ndarray]:
    required = (
        "spot_open",
        "inverse_open",
        "inverse_high",
        "funding_total",
        "funding_after_open",
    )
    missing = [name for name in required if name not in panel]
    if missing:
        raise ValueError(f"inverse panel missing: {', '.join(missing)}")
    arrays = {name: np.asarray(panel[name], dtype=np.float64) for name in required}
    if any(array.shape != (days.size, symbols.size) for array in arrays.values()):
        raise ValueError("inverse panel shape mismatch")
    return arrays


def simulate(
    *,
    days: np.ndarray,
    symbols: np.ndarray,
    panel: dict[str, np.ndarray],
    transition_cost_bps: float,
    funding_multiplier: float = 1.0,
    funding_sweep_cost_bps: float = 0.0,
) -> tuple[dict[str, object], dict[str, np.ndarray]]:
    days = np.asarray(days, dtype=np.int64)
    symbols = np.asarray(symbols)
    arrays = _validate_panel(days, symbols, panel)
    if transition_cost_bps < 0.0:
        raise ValueError("inverse transition cost cannot be negative")
    if funding_sweep_cost_bps < 0.0:
        raise ValueError("funding sweep cost cannot be negative")
    shape = (days.size, symbols.size)
    slot_capital = REFERENCE_CAPITAL / symbols.size
    mark_component = np.zeros(shape, dtype=np.float64)
    funding_component = np.zeros(shape, dtype=np.float64)
    sweep_cost_component = np.zeros(shape, dtype=np.float64)
    cost_component = np.zeros(shape, dtype=np.float64)
    active = np.zeros(shape, dtype=np.bool_)

    for column in range(symbols.size):
        common = np.logical_and.reduce(
            [np.isfinite(arrays[name][:, column]) for name in arrays]
        )
        finite = np.flatnonzero(common)
        first, last = int(finite[0]), int(finite[-1])
        spot_entry = float(arrays["spot_open"][first, column])
        inverse_entry = float(arrays["inverse_open"][first, column])
        coin_qty = slot_capital / spot_entry
        inverse_notional = coin_qty * inverse_entry
        cost_component[first, column] -= (
            slot_capital * transition_cost_bps / 10_000.0
        )

        for day in range(first, last):
            active[day, column] = True
            spot_now = float(arrays["spot_open"][day, column])
            spot_next = float(arrays["spot_open"][day + 1, column])
            inverse_now = float(arrays["inverse_open"][day, column])
            inverse_next = float(arrays["inverse_open"][day + 1, column])
            coin_now = (
                coin_qty
                + inverse_notional * (1.0 / inverse_now - 1.0 / inverse_entry)
            )
            coin_next_before_funding = (
                coin_qty
                + inverse_notional * (1.0 / inverse_next - 1.0 / inverse_entry)
            )
            mark_component[day, column] = (
                coin_next_before_funding * spot_next - coin_now * spot_now
            )
            rate = float(
                arrays["funding_after_open"][day, column]
                if day == first
                else arrays["funding_total"][day, column]
            )
            # Sweep each funding cash flow at its event-day mark.  For an
            # inverse contract, (N / mark) * rate coins are worth N * rate USD
            # at that same mark.  This prevents unplanned beta in accumulated
            # funding coins; the sweep friction is charged separately.
            funding_cash = funding_multiplier * inverse_notional * rate
            funding_component[day, column] = funding_cash
            sweep_cost_component[day, column] -= (
                abs(funding_cash) * funding_sweep_cost_bps / 10_000.0
            )

        cost_component[last, column] -= (
            slot_capital * transition_cost_bps / 10_000.0
        )

    net_matrix = (
        mark_component + funding_component + sweep_cost_component + cost_component
    )
    daily = np.sum(net_matrix, axis=1)
    by_symbol = np.sum(net_matrix, axis=0)
    metrics = _path_metrics(
        daily,
        days,
        REFERENCE_CAPITAL,
        {str(symbol): float(value) for symbol, value in zip(symbols, by_symbol)},
    )
    totals = {
        "coin_and_inverse_mark_pnl": float(np.sum(mark_component)),
        "funding_pnl": float(np.sum(funding_component)),
        "funding_sweep_cost_pnl": float(-np.sum(sweep_cost_component)),
        "transition_cost_pnl": float(-np.sum(cost_component)),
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
        raise AssertionError("inverse aggregate ledger does not reconcile")
    ledger = {
        "day_ms": np.repeat(days, symbols.size),
        "symbol": np.tile(symbols, days.size),
        "active": active.reshape(-1),
        "coin_and_inverse_mark_pnl": mark_component.reshape(-1),
        "funding_pnl": funding_component.reshape(-1),
        "funding_sweep_cost_pnl": sweep_cost_component.reshape(-1),
        "cost_pnl": cost_component.reshape(-1),
        "net_pnl": net_matrix.reshape(-1),
    }
    return {
        "metrics": metrics,
        "components": totals,
        "active_symbol_days": int(np.count_nonzero(active)),
    }, ledger


def stress_inverse_margin(
    *,
    days: np.ndarray,
    symbols: np.ndarray,
    panel: dict[str, np.ndarray],
    maintenance_rate: float,
    transition_cost_bps: float = 18.0,
) -> dict[str, object]:
    days = np.asarray(days, dtype=np.int64)
    symbols = np.asarray(symbols)
    arrays = _validate_panel(days, symbols, panel)
    if maintenance_rate <= 0.0:
        raise ValueError("inverse maintenance rate must be positive")
    slot_capital = REFERENCE_CAPITAL / symbols.size
    rows: list[dict[str, object]] = []
    for column, symbol_value in enumerate(symbols):
        common = np.logical_and.reduce(
            [np.isfinite(arrays[name][:, column]) for name in arrays]
        )
        finite = np.flatnonzero(common)
        first, last = int(finite[0]), int(finite[-1])
        spot_entry = float(arrays["spot_open"][first, column])
        inverse_entry = float(arrays["inverse_open"][first, column])
        initial_coin = slot_capital / spot_entry
        inverse_notional = initial_coin * inverse_entry
        coin_balance = initial_coin - (
            slot_capital * transition_cost_bps / 10_000.0 / spot_entry
        )
        minimum_coin_equity = np.inf
        minimum_buffer = np.inf
        minimum_day = first
        funding_debits_coin = 0.0
        for day in range(first, last):
            inverse_open = float(arrays["inverse_open"][day, column])
            inverse_high = float(arrays["inverse_high"][day, column])
            if inverse_open <= 0.0 or inverse_high < inverse_open:
                raise ValueError(f"invalid inverse stress mark: {symbol_value}")
            rate = float(
                arrays["funding_after_open"][day, column]
                if day == first
                else arrays["funding_total"][day, column]
            )
            debit = min(inverse_notional / inverse_open * rate, 0.0)
            coin_balance += debit
            funding_debits_coin -= debit
            coin_equity = coin_balance + inverse_notional * (
                1.0 / inverse_high - 1.0 / inverse_entry
            )
            maintenance_coin = maintenance_rate * inverse_notional / inverse_high
            buffer = coin_equity / maintenance_coin
            if buffer < minimum_buffer:
                minimum_buffer = buffer
                minimum_coin_equity = coin_equity
                minimum_day = day
        rows.append(
            {
                "symbol": str(symbol_value),
                "minimum_coin_equity": float(minimum_coin_equity),
                "minimum_maintenance_buffer": float(minimum_buffer),
                "minimum_day_ms": int(days[minimum_day]),
                "conservative_funding_debits_coin": float(funding_debits_coin),
            }
        )
    minimum_buffer = min(float(row["minimum_maintenance_buffer"]) for row in rows)
    minimum_coin_equity = min(float(row["minimum_coin_equity"]) for row in rows)
    return {
        "maintenance_rate": maintenance_rate,
        "minimum_sleeve_maintenance_buffer": minimum_buffer,
        "minimum_sleeve_coin_equity": minimum_coin_equity,
        "by_symbol": rows,
        "passed": (
            minimum_buffer >= MIN_MAINTENANCE_BUFFER and minimum_coin_equity > 0.0
        ),
    }


def run(
    funding_root: Path,
    inverse_kline_root: Path,
    spot_kline_root: Path,
    output: Path | None,
    ledger_output: Path | None,
) -> dict[str, object]:
    days, symbols, panel, metadata = load_panel(
        funding_root, inverse_kline_root, spot_kline_root
    )
    baseline, ledger = simulate(
        days=days,
        symbols=symbols,
        panel=panel,
        transition_cost_bps=18.0,
        funding_sweep_cost_bps=25.0,
    )
    adverse, _ = simulate(
        days=days,
        symbols=symbols,
        panel=panel,
        transition_cost_bps=25.0,
        funding_sweep_cost_bps=50.0,
    )
    inverted, _ = simulate(
        days=days,
        symbols=symbols,
        panel=panel,
        transition_cost_bps=18.0,
        funding_multiplier=-1.0,
        funding_sweep_cost_bps=25.0,
    )
    zero, _ = simulate(
        days=days,
        symbols=symbols,
        panel=panel,
        transition_cost_bps=18.0,
        funding_multiplier=0.0,
        funding_sweep_cost_bps=25.0,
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
    risk_core = [
        row
        for row in risk_grid
        if float(row["maintenance_rate"]) <= CORE_MAX_MAINTENANCE_RATE
    ]
    risk_passed = all(bool(row["passed"]) for row in risk_core)

    ledger_record = {
        "path": None,
        "sha256": None,
        "rows": int(ledger["net_pnl"].size),
        "reconciled": True,
        "versioned": False,
    }
    if ledger_output:
        if ledger_output.exists():
            raise FileExistsError(f"inverse ledger already exists: {ledger_output}")
        ledger_output.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(ledger_output, **ledger)
        with np.load(ledger_output, allow_pickle=False) as persisted:
            persisted_net = float(np.sum(persisted["net_pnl"]))
        if not np.isclose(
            persisted_net, baseline["components"]["net_pnl"], atol=1e-8
        ):
            raise AssertionError("persisted inverse ledger does not reconcile")
        ledger_record.update(
            {"path": str(ledger_output), "sha256": _sha256(ledger_output)}
        )

    metrics = baseline["metrics"]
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
    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT_INVERSE_CARRY_SCREEN",
        "lineage_id": "M03-LINEAGE-006-INVERSE-COIN-COLLATERAL-CARRY",
        "mechanism": "coin collateral plus short inverse perpetual",
        "parameters_optimized": False,
        "symbols_selected_by_performance": False,
        "symbols": symbols.tolist(),
        "metadata": metadata,
        "cost_contract": {
            "baseline_transition_bps": 18.0,
            "adverse_transition_bps": 25.0,
            "baseline_funding_sweep_bps": 25.0,
            "adverse_funding_sweep_bps": 50.0,
        },
        "baseline": baseline,
        "adverse_cost": adverse,
        "controls": {
            "funding_sign_inverted": inverted,
            "funding_zero_basis_only": zero,
        },
        "risk_contract": {
            "maintenance_rates": list(MAINTENANCE_RATES),
            "core_maximum_maintenance_rate": CORE_MAX_MAINTENANCE_RATE,
            "minimum_maintenance_buffer": MIN_MAINTENANCE_BUFFER,
            "positive_funding_excluded": True,
            "negative_funding_charged_before_stress": True,
        },
        "risk_grid": risk_grid,
        "economic_screen_passed": economic_passed,
        "structural_margin_screen_passed": risk_passed,
        "development_screen_passed": economic_passed and risk_passed,
        "ledger": ledger_record,
        "qualification_status": "NOT_QUALIFIED_EVENT_TIME_CAPACITY_AND_VENUE_REPLICATION_REQUIRED",
        "sealed_files_opened": 0,
        "binance_endpoints_called": 0,
        "b10_validation_policy": "CONSUMED_PROHIBITED_NOT_READ",
        "b10_test_confirmation": "SEALED_UNOPENED",
        "independent_cross_agent_reproduction": "PENDING",
    }
    if output:
        if output.exists():
            raise FileExistsError(f"inverse result already exists: {output}")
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
    parser.add_argument("--ledger-output", type=Path)
    args = parser.parse_args()
    result = run(
        args.funding_root,
        args.inverse_kline_root,
        args.spot_kline_root,
        args.output,
        args.ledger_output,
    )
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
