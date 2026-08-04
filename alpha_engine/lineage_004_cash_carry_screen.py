"""Funding-only feasibility screen for M03 lineage-004 cash-and-carry."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from .portfolio import _path_metrics


REFERENCE_CAPITAL = 100_000.0
DEVELOPMENT_END_MS_EXCLUSIVE = int(np.datetime64("2025-12-08", "ms").astype(np.int64))
EXPECTED_MANIFEST_SHA256 = "5164b7b02a07c1e57a1ce81e7ce876e77460d6863c95a1c1b9482b89922435bb"
CONTROL_SEED = 20260812
DAY_MS = 86_400_000


@dataclass(frozen=True)
class CashCarryConfig:
    lookback_days: int
    minimum_hold_days: int
    threshold_bps: float

    @property
    def identity(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))

    @property
    def candidate_id(self) -> str:
        digest = hashlib.sha256(self.identity.encode("ascii")).hexdigest()
        return f"CARRY-{digest[:12]}"


def config_space() -> list[CashCarryConfig]:
    return [
        CashCarryConfig(lookback, hold, threshold)
        for lookback in (1, 3, 7)
        for hold in (1, 7, 28)
        for threshold in (0.0, 2.0, 5.0)
    ]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_daily_funding(
    bybit_root: Path,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, object]]:
    manifest_path = bybit_root / "manifest.json"
    if _sha256(manifest_path) != EXPECTED_MANIFEST_SHA256:
        raise ValueError("lineage-004 Bybit DEVELOPMENT manifest checksum mismatch")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["phase"] != "DEVELOPMENT_OPEN" or manifest["sealed_holdout_acquired"]:
        raise PermissionError("lineage-004 accepts open DEVELOPMENT data only")
    if int(manifest["requested_period_ms"][1]) > DEVELOPMENT_END_MS_EXCLUSIVE:
        raise PermissionError("lineage-004 data extends beyond DEVELOPMENT")
    if manifest["credentials_used"] or manifest["order_endpoints_used"]:
        raise PermissionError("lineage-004 source contract violated")

    start_ms, end_ms = (int(value) for value in manifest["requested_period_ms"])
    days = np.arange(start_ms, end_ms, DAY_MS, dtype=np.int64)
    symbols = np.asarray([str(value) for value in manifest["symbols"]])
    funding = np.full((days.size, symbols.size), np.nan, dtype=np.float64)
    day_to_row = {int(day): row for row, day in enumerate(days)}
    artifacts = {str(row["symbol"]): row for row in manifest["artifacts"]}
    coverage: dict[str, object] = {}

    for column, symbol_value in enumerate(symbols):
        symbol = str(symbol_value)
        artifact = artifacts[symbol]
        path = bybit_root / artifact["relative_path"]
        if _sha256(path) != artifact["sha256"]:
            raise ValueError(f"Bybit funding checksum mismatch for {symbol}")
        with np.load(path, allow_pickle=False) as source:
            timestamps = source["timestamp_ms"]
            rates = source["funding_rate"]
        daily: dict[int, float] = {}
        for timestamp, rate in zip(timestamps, rates):
            day = int(timestamp) // DAY_MS * DAY_MS
            if day in day_to_row:
                daily[day] = daily.get(day, 0.0) + float(rate)
        for day, rate in daily.items():
            funding[day_to_row[day], column] = rate
        finite = np.flatnonzero(np.isfinite(funding[:, column]))
        coverage[symbol] = {
            "days": int(finite.size),
            "first_day_ms": int(days[finite[0]]) if finite.size else None,
            "last_day_ms": int(days[finite[-1]]) if finite.size else None,
        }

    metadata = {
        "bybit_manifest_sha256": _sha256(manifest_path),
        "period_ms": [start_ms, end_ms],
        "coverage": coverage,
    }
    return days, symbols, funding, metadata


def simulate(
    *,
    days: np.ndarray,
    symbols: np.ndarray,
    funding: np.ndarray,
    config: CashCarryConfig,
    transition_cost_bps: float,
    invert: bool = False,
) -> dict[str, object]:
    if funding.shape != (days.size, symbols.size):
        raise ValueError("funding shape mismatch")
    slot_capital = REFERENCE_CAPITAL / symbols.size
    perp_notional = slot_capital / 2.0
    threshold = config.threshold_bps / 10_000.0
    states = np.zeros(symbols.size, dtype=np.int8)
    ages = np.zeros(symbols.size, dtype=np.int64)
    daily_pnl = np.zeros(days.size, dtype=np.float64)
    symbol_pnl = np.zeros(symbols.size, dtype=np.float64)
    gross_funding = 0.0
    switching_cost = 0.0
    transitions = 0
    active_symbol_days = 0

    for day in range(days.size):
        for column in range(symbols.size):
            current = int(states[column])
            desired = 0
            if day >= config.lookback_days and np.isfinite(funding[day, column]):
                history = funding[day - config.lookback_days : day, column]
                if np.all(np.isfinite(history)):
                    forecast = float(np.mean(history))
                    if forecast > threshold:
                        desired = -1 if invert else 1
            if current and desired != current and ages[column] < config.minimum_hold_days:
                desired = current
            if desired != current:
                cost = slot_capital * transition_cost_bps / 10_000.0
                daily_pnl[day] -= cost
                symbol_pnl[column] -= cost
                switching_cost += cost
                transitions += 1
                states[column] = desired
                ages[column] = 0
            if states[column] and np.isfinite(funding[day, column]):
                payment = perp_notional * float(states[column]) * float(funding[day, column])
                daily_pnl[day] += payment
                symbol_pnl[column] += payment
                gross_funding += payment
                active_symbol_days += 1
                ages[column] += 1

    for column in np.flatnonzero(states):
        cost = slot_capital * transition_cost_bps / 10_000.0
        daily_pnl[-1] -= cost
        symbol_pnl[column] -= cost
        switching_cost += cost
        transitions += 1

    metrics = _path_metrics(
        daily_pnl,
        days,
        REFERENCE_CAPITAL,
        {str(symbol): float(value) for symbol, value in zip(symbols, symbol_pnl)},
    )
    return {
        "candidate_id": config.candidate_id,
        "parameters": asdict(config),
        "transition_cost_bps": transition_cost_bps,
        "metrics": metrics,
        "gross_funding_pnl": gross_funding,
        "switching_cost_pnl": switching_cost,
        "transitions": transitions,
        "active_symbol_days": active_symbol_days,
    }


def passes_screen(
    *,
    positive_configurations: int,
    best: dict[str, object],
    adverse: dict[str, object],
    placebo: dict[str, object],
) -> bool:
    metrics = best["metrics"]
    return (
        positive_configurations >= 9
        and float(metrics["net_pnl"]) > 0
        and float(adverse["metrics"]["net_pnl"]) > 0
        and int(metrics["positive_chronological_halves"]) == 2
        and int(metrics["positive_years"]) >= 3
        and float(metrics["leave_best_symbol_pnl"]) > 0
        and float(metrics["leave_best_month_pnl"]) > 0
        and metrics["max_single_symbol_share"] is not None
        and float(metrics["max_single_symbol_share"]) <= 0.40
        and float(placebo["metrics"]["net_pnl"]) <= 0
    )


def run(bybit_root: Path, output: Path | None) -> dict[str, object]:
    days, symbols, funding, metadata = load_daily_funding(bybit_root)
    baseline = [
        simulate(
            days=days,
            symbols=symbols,
            funding=funding,
            config=config,
            transition_cost_bps=18.0,
        )
        for config in config_space()
    ]
    baseline.sort(key=lambda row: float(row["metrics"]["net_pnl"]), reverse=True)
    best_config = CashCarryConfig(**baseline[0]["parameters"])
    adverse = simulate(
        days=days,
        symbols=symbols,
        funding=funding,
        config=best_config,
        transition_cost_bps=25.0,
    )
    inverted = simulate(
        days=days,
        symbols=symbols,
        funding=funding,
        config=best_config,
        transition_cost_bps=18.0,
        invert=True,
    )
    rng = np.random.default_rng(CONTROL_SEED)
    permuted = funding.copy()
    for column in range(permuted.shape[1]):
        finite = np.flatnonzero(np.isfinite(permuted[:, column]))
        permuted[finite, column] = permuted[rng.permutation(finite), column]
    placebo = simulate(
        days=days,
        symbols=symbols,
        funding=permuted,
        config=best_config,
        transition_cost_bps=18.0,
    )

    positive = sum(float(row["metrics"]["net_pnl"]) > 0 for row in baseline)
    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT_SCREEN",
        "lineage_id": "M03-LINEAGE-004-SINGLE-VENUE-CASH-CARRY",
        "mechanism": "lagged positive absolute funding captured by long-spot short-perpetual pair",
        "metadata": metadata,
        "symbols": symbols.tolist(),
        "research_budget": {
            "configurations": len(baseline),
            "lookbacks_days": [1, 3, 7],
            "minimum_holds_days": [1, 7, 28],
            "thresholds_bps_per_day": [0.0, 2.0, 5.0],
            "weights_optimized": False,
        },
        "cost_contract": {
            "baseline_transition_bps": 18.0,
            "baseline_round_trip_bps": 36.0,
            "adverse_transition_bps": 25.0,
            "adverse_round_trip_bps": 50.0,
        },
        "scope_limit": "FUNDING_ONLY_NOT_A_TRADABLE_REPLAY",
        "positive_baseline_configurations": positive,
        "best": baseline[0],
        "adverse_cost_best": adverse,
        "negative_controls": {
            "inverted_best": inverted,
            "time_permuted_best": placebo,
            "permutation_seed": CONTROL_SEED,
            "permutation_gate": "NET_PNL_MUST_BE_NON_POSITIVE",
        },
        "surface": baseline,
        "screen_passed": passes_screen(
            positive_configurations=positive,
            best=baseline[0],
            adverse=adverse,
            placebo=placebo,
        ),
        "sealed_files_opened": 0,
        "b10_validation_policy": "CONSUMED_PROHIBITED_NOT_READ",
        "b10_test_confirmation": "SEALED_UNOPENED",
        "independent_cross_agent_reproduction": "PENDING",
    }
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bybit-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.bybit_root, args.output)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
