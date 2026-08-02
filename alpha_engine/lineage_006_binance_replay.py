"""Target-venue Binance replay for the frozen Lineage-006 v2 mechanism."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .lineage_005_carry_replay import DAY_MS, _sha256
from .lineage_006_inverse_carry import (
    CORE_MAX_MAINTENANCE_RATE,
    MAINTENANCE_RATES,
    MIN_MAINTENANCE_BUFFER,
    simulate,
    stress_inverse_margin,
)


EXPECTED_STATIC_MANIFEST_SHA256 = (
    "e1c278a559dfbe9769af988dcec20ebaebbcbfd90927ad35439ddb315760345f"
)
EXPECTED_FUNDING_MANIFEST_SHA256 = (
    "d598009aa0a060865be7d0b9a31b01a9e1888ab87051dc9ae0cdf25a75b83a6b"
)
SYMBOLS = ("BTCUSD_PERP", "ETHUSD_PERP", "XRPUSD_PERP")
REPLAY_START_MS = 1_656_633_600_000
REPLAY_END_MS_EXCLUSIVE = 1_735_689_600_000
MIDNIGHT_JITTER_MS = 1000


def _load_manifest(
    path: Path, expected_sha256: str, allowed_phases: tuple[str, ...]
) -> dict[str, object]:
    if _sha256(path) != expected_sha256:
        raise ValueError(f"Binance DEVELOPMENT manifest checksum mismatch: {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("phase") not in allowed_phases:
        raise PermissionError(f"unexpected Binance DEVELOPMENT phase: {path}")
    if manifest.get("sealed_holdout_acquired"):
        raise PermissionError("sealed Binance data cannot enter DEVELOPMENT replay")
    if manifest.get("credentials_used") or manifest.get("order_endpoints_used"):
        raise PermissionError("Binance DEVELOPMENT source contract violated")
    if manifest.get("mainnet_execution_used"):
        raise PermissionError("operational mainnet evidence cannot enter DEVELOPMENT replay")
    return manifest


def _crosscheck_static_funding(
    static_timestamps: np.ndarray,
    static_rates: np.ndarray,
    api_timestamps: np.ndarray,
    api_rates: np.ndarray,
) -> int:
    static_timestamps = np.asarray(static_timestamps, dtype=np.int64)
    static_rates = np.asarray(static_rates, dtype=np.float64)
    api_timestamps = np.asarray(api_timestamps, dtype=np.int64)
    api_rates = np.asarray(api_rates, dtype=np.float64)
    if static_timestamps.shape != static_rates.shape or api_timestamps.shape != api_rates.shape:
        raise ValueError("funding crosscheck shape mismatch")
    api_by_time = {int(timestamp): float(rate) for timestamp, rate in zip(api_timestamps, api_rates)}
    if len(api_by_time) != api_timestamps.size:
        raise ValueError("duplicate public funding timestamp")
    for timestamp, rate in zip(static_timestamps, static_rates):
        observed = api_by_time.get(int(timestamp))
        if observed is None or not np.isclose(float(rate), observed, rtol=0.0, atol=1e-12):
            raise ValueError(f"static/API funding disagreement at {int(timestamp)}")
    return int(static_timestamps.size)


def _daily_funding(
    timestamps: np.ndarray,
    rates: np.ndarray,
    days: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    timestamps = np.asarray(timestamps, dtype=np.int64)
    rates = np.asarray(rates, dtype=np.float64)
    days = np.asarray(days, dtype=np.int64)
    if timestamps.shape != rates.shape or np.any(~np.isfinite(rates)):
        raise ValueError("invalid public funding arrays")
    totals = np.zeros(days.size, dtype=np.float64)
    after_open = np.zeros(days.size, dtype=np.float64)
    day_to_row = {int(day): row for row, day in enumerate(days)}
    for timestamp, rate in zip(timestamps, rates):
        day = int(timestamp) // DAY_MS * DAY_MS
        row = day_to_row.get(day)
        if row is None:
            continue
        totals[row] += float(rate)
        # Historical Binance event timestamps can carry 1–71 ms of positive
        # jitter around 00:00 UTC. Treat that event as contemporaneous with the
        # daily open, matching the v2 causal entry convention.
        if int(timestamp) - day > MIDNIGHT_JITTER_MS:
            after_open[row] += float(rate)
    return totals, after_open


def load_panel(
    static_root: Path,
    funding_root: Path,
    replay_start_ms: int = REPLAY_START_MS,
) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray], dict[str, object]]:
    static_manifest_path = static_root / "manifest.json"
    funding_manifest_path = funding_root / "manifest.json"
    static_manifest = _load_manifest(
        static_manifest_path,
        EXPECTED_STATIC_MANIFEST_SHA256,
        ("DEVELOPMENT_OPEN_BLOCKED_BY_FUNDING_GAPS",),
    )
    funding_manifest = _load_manifest(
        funding_manifest_path,
        EXPECTED_FUNDING_MANIFEST_SHA256,
        ("DEVELOPMENT_OPEN",),
    )
    if tuple(row["inverse_symbol"] for row in static_manifest["artifacts"]) != SYMBOLS:
        raise ValueError("Binance static universe drift")
    if tuple(funding_manifest["symbols"]) != SYMBOLS:
        raise ValueError("Binance public funding universe drift")
    if tuple(int(value) for value in funding_manifest["requested_period_ms"]) != (
        1_609_459_200_000,
        REPLAY_END_MS_EXCLUSIVE,
    ):
        raise ValueError("Binance public funding period drift")
    if not 1_609_459_200_000 <= replay_start_ms < REPLAY_END_MS_EXCLUSIVE:
        raise ValueError("Binance replay start outside DEVELOPMENT scope")

    days = np.arange(replay_start_ms, REPLAY_END_MS_EXCLUSIVE, DAY_MS, dtype=np.int64)
    symbols = np.asarray(SYMBOLS)
    shape = (days.size, symbols.size)
    panel = {
        name: np.full(shape, np.nan, dtype=np.float64)
        for name in (
            "spot_open",
            "spot_turnover_usd",
            "inverse_open",
            "inverse_high",
            "inverse_contract_volume",
            "inverse_base_volume",
            "funding_total",
            "funding_after_open",
        )
    }
    day_to_row = {int(day): row for row, day in enumerate(days)}
    static_artifacts = {
        str(row["inverse_symbol"]): row for row in static_manifest["artifacts"]
    }
    funding_artifacts = {
        str(row["symbol"]): row for row in funding_manifest["artifacts"]
    }
    coverage: dict[str, object] = {}
    overlap_total = 0

    for column, symbol in enumerate(SYMBOLS):
        static_artifact = static_artifacts[symbol]
        static_path = static_root / str(static_artifact["relative_path"])
        if _sha256(static_path) != static_artifact["sha256"]:
            raise ValueError(f"Binance static artifact checksum mismatch: {symbol}")
        funding_artifact = funding_artifacts[symbol]
        funding_path = funding_root / str(funding_artifact["relative_path"])
        if _sha256(funding_path) != funding_artifact["sha256"]:
            raise ValueError(f"Binance public funding checksum mismatch: {symbol}")

        with np.load(static_path, allow_pickle=False) as source:
            spot_times = source["spot_open_time_ms"]
            spot_open = source["spot_open"]
            spot_turnover = source["spot_quote_volume"]
            inverse_times = source["inverse_open_time_ms"]
            inverse_open = source["inverse_open"]
            inverse_high = source["inverse_high"]
            inverse_contract_volume = source["inverse_contract_volume"]
            inverse_base_volume = source["inverse_base_volume"]
            static_funding_times = source["funding_timestamp_ms"]
            static_funding_rates = source["funding_rate"]
        for timestamps, values_by_name in (
            (spot_times, (("spot_open", spot_open), ("spot_turnover_usd", spot_turnover))),
            (
                inverse_times,
                (
                    ("inverse_open", inverse_open),
                    ("inverse_high", inverse_high),
                    ("inverse_contract_volume", inverse_contract_volume),
                    ("inverse_base_volume", inverse_base_volume),
                ),
            ),
        ):
            for source_row, timestamp in enumerate(timestamps):
                row = day_to_row.get(int(timestamp))
                if row is None:
                    continue
                for name, values in values_by_name:
                    panel[name][row, column] = float(values[source_row])

        with np.load(funding_path, allow_pickle=False) as source:
            api_times = source["timestamp_ms"]
            api_rates = source["funding_rate"]
        overlap = _crosscheck_static_funding(
            static_funding_times, static_funding_rates, api_times, api_rates
        )
        overlap_total += overlap
        totals, after_open = _daily_funding(api_times, api_rates, days)
        panel["funding_total"][:, column] = totals
        panel["funding_after_open"][:, column] = after_open

        common = np.logical_and.reduce(
            [np.isfinite(panel[name][:, column]) for name in panel]
        )
        if not np.all(common):
            missing = int(np.count_nonzero(~common))
            raise ValueError(f"non-contiguous Binance replay panel: {symbol} ({missing})")
        coverage[symbol] = {
            "days": int(days.size),
            "first_day_ms": int(days[0]),
            "last_day_ms": int(days[-1]),
            "api_funding_events_in_replay": int(
                np.count_nonzero(
                    np.logical_and(api_times >= replay_start_ms, api_times < REPLAY_END_MS_EXCLUSIVE)
                )
            ),
            "static_api_exact_matches": overlap,
        }

    metadata = {
        "static_manifest_sha256": _sha256(static_manifest_path),
        "public_funding_manifest_sha256": _sha256(funding_manifest_path),
        "replay_period_ms": [replay_start_ms, REPLAY_END_MS_EXCLUSIVE],
        "coverage": coverage,
        "static_api_exact_matches": overlap_total,
        "public_get_request_pages": len(funding_manifest["request_pages"]),
    }
    return days, symbols, panel, metadata


def run(
    static_root: Path,
    funding_root: Path,
    output: Path | None,
    ledger_output: Path | None,
) -> dict[str, object]:
    days, symbols, panel, metadata = load_panel(static_root, funding_root)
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
    risk_passed = all(
        bool(row["passed"])
        for row in risk_grid
        if float(row["maintenance_rate"]) <= CORE_MAX_MAINTENANCE_RATE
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

    ledger_record = {
        "path": None,
        "sha256": None,
        "rows": int(ledger["net_pnl"].size),
        "reconciled": True,
        "versioned": False,
    }
    if ledger_output:
        if ledger_output.exists():
            raise FileExistsError(f"Binance inverse ledger exists: {ledger_output}")
        ledger_output.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(ledger_output, **ledger)
        if not np.isclose(float(np.sum(ledger["net_pnl"])), baseline["components"]["net_pnl"]):
            raise AssertionError("Binance inverse ledger does not reconcile")
        ledger_record.update({"path": str(ledger_output), "sha256": _sha256(ledger_output)})

    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT_TARGET_VENUE_REPLAY",
        "lineage_id": "M03-LINEAGE-006-INVERSE-COIN-COLLATERAL-CARRY",
        "venue": "BINANCE_COIN_M",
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
        "controls": {"funding_sign_inverted": inverted, "funding_zero_basis_only": zero},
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
        "qualification_status": "NOT_QUALIFIED_CAPACITY_TIERED_LIQUIDATION_AND_EXIT_MODEL_REQUIRED",
        "sealed_files_opened": 0,
        "public_market_data_endpoint": "/dapi/v1/fundingRate",
        "credentials_used": False,
        "account_endpoints_used": False,
        "order_endpoints_used": False,
        "mainnet_execution_used": False,
        "b10_validation_policy": "CONSUMED_PROHIBITED_NOT_READ",
        "b10_test_confirmation": "SEALED_UNOPENED",
        "independent_cross_agent_reproduction": "PENDING",
    }
    if output:
        if output.exists():
            raise FileExistsError(f"Binance inverse result exists: {output}")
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
