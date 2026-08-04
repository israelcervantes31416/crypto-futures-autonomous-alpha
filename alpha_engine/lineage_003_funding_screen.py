"""Causal funding-only screen for M03 lineage-003."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from .portfolio import _path_metrics


REFERENCE_CAPITAL = 100_000.0
BINANCE_CACHE_SHA256 = "ac4eaa3d2df373bae67d6415e38363724ee8bd6e905113c821bb284e2887a530"
DEVELOPMENT_END_MS_EXCLUSIVE = int(
    np.datetime64("2025-12-08", "ms").astype(np.int64)
)
CONTROL_SEED = 20260811
DAY_MS = 86_400_000


@dataclass(frozen=True)
class ScreenConfig:
    lookback_days: int
    minimum_hold_days: int
    threshold_bps: float

    @property
    def identity(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))

    @property
    def candidate_id(self) -> str:
        digest = hashlib.sha256(self.identity.encode("ascii")).hexdigest()
        return f"FUND-{digest[:12]}"


def config_space() -> list[ScreenConfig]:
    return [
        ScreenConfig(lookback, hold, threshold)
        for lookback in (1, 3, 7)
        for hold in (1, 3, 7)
        for threshold in (0.0, 2.0, 5.0)
    ]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_spreads(
    *, binance_cache: Path, bybit_root: Path
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, object]]:
    if _sha256(binance_cache) != BINANCE_CACHE_SHA256:
        raise ValueError("lineage-003 Binance DEVELOPMENT cache checksum mismatch")
    manifest_path = bybit_root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["phase"] != "DEVELOPMENT_OPEN":
        raise PermissionError("lineage-003 loader accepts DEVELOPMENT_OPEN only")
    if manifest["sealed_holdout_acquired"]:
        raise PermissionError("lineage-003 screen refuses sealed Bybit data")
    if int(manifest["requested_period_ms"][1]) > DEVELOPMENT_END_MS_EXCLUSIVE:
        raise PermissionError("lineage-003 Bybit data extends beyond DEVELOPMENT")
    if manifest["credentials_used"] or manifest["order_endpoints_used"]:
        raise PermissionError("lineage-003 source contract violated")
    with np.load(binance_cache, allow_pickle=False) as source:
        days = source["day_ms"].copy()
        binance_symbols = [str(value) for value in source["symbols"]]
        binance_funding = source["funding_rate"].copy()
        membership = source["membership"].copy()
    period = (days >= int(manifest["requested_period_ms"][0])) & (
        days < int(manifest["requested_period_ms"][1])
    )
    days = days[period]
    binance_funding = binance_funding[period]
    membership = membership[period]
    symbol_to_column = {symbol: column for column, symbol in enumerate(binance_symbols)}
    symbols = [str(value) for value in manifest["symbols"]]
    spreads = np.full((days.size, len(symbols)), np.nan, dtype=np.float64)
    available = np.zeros_like(spreads, dtype=np.bool_)
    day_to_row = {int(day): row for row, day in enumerate(days)}
    coverage: dict[str, object] = {}
    artifacts = {str(row["symbol"]): row for row in manifest["artifacts"]}
    for target_column, symbol in enumerate(symbols):
        if symbol not in symbol_to_column or symbol not in artifacts:
            coverage[symbol] = {"common_days": 0, "reason": "NOT_IN_BOTH_SOURCES"}
            continue
        artifact = artifacts[symbol]
        path = bybit_root / artifact["relative_path"]
        if _sha256(path) != artifact["sha256"]:
            raise ValueError(f"Bybit funding checksum mismatch for {symbol}")
        with np.load(path, allow_pickle=False) as source:
            timestamps = source["timestamp_ms"]
            rates = source["funding_rate"]
        bybit_daily: dict[int, float] = {}
        for timestamp, rate in zip(timestamps, rates):
            day = int(timestamp) // DAY_MS * DAY_MS
            bybit_daily[day] = bybit_daily.get(day, 0.0) + float(rate)
        source_column = symbol_to_column[symbol]
        for day, bybit_rate in bybit_daily.items():
            row = day_to_row.get(day)
            if row is None:
                continue
            binance_rate = float(binance_funding[row, source_column])
            if membership[row, source_column] and np.isfinite(binance_rate):
                spreads[row, target_column] = bybit_rate - binance_rate
                available[row, target_column] = True
        finite_rows = np.flatnonzero(available[:, target_column])
        coverage[symbol] = {
            "common_days": int(finite_rows.size),
            "first_day_ms": int(days[finite_rows[0]]) if finite_rows.size else None,
            "last_day_ms": int(days[finite_rows[-1]]) if finite_rows.size else None,
        }
    metadata = {
        "binance_cache_sha256": _sha256(binance_cache),
        "bybit_manifest_sha256": _sha256(manifest_path),
        "period_ms": [int(days[0]), int(days[-1]) + DAY_MS],
        "coverage": coverage,
    }
    return days, np.asarray(symbols), spreads, metadata


def simulate(
    *,
    days: np.ndarray,
    symbols: np.ndarray,
    spreads: np.ndarray,
    config: ScreenConfig,
    transition_cost_bps: float,
    invert: bool = False,
) -> dict[str, object]:
    if spreads.shape != (days.size, symbols.size):
        raise ValueError("funding spread shape mismatch")
    slot_capital = REFERENCE_CAPITAL / symbols.size
    leg_notional = slot_capital / 2.0
    daily = np.zeros(days.size, dtype=np.float64)
    symbol_pnl = np.zeros(symbols.size, dtype=np.float64)
    gross_funding = 0.0
    switching_cost = 0.0
    transitions = 0
    active_symbol_days = 0
    states = np.zeros(symbols.size, dtype=np.int8)
    ages = np.zeros(symbols.size, dtype=np.int64)
    threshold = config.threshold_bps / 10_000.0
    for day in range(days.size):
        for column in range(symbols.size):
            current = int(states[column])
            desired = 0
            if day >= config.lookback_days:
                history = spreads[day - config.lookback_days : day, column]
                if np.all(np.isfinite(history)) and np.isfinite(spreads[day, column]):
                    forecast = float(np.mean(history))
                    if abs(forecast) >= threshold and forecast != 0:
                        desired = 1 if forecast > 0 else -1
                        if invert:
                            desired *= -1
            if current and desired != current and ages[column] < config.minimum_hold_days:
                desired = current
            if desired != current:
                multiplier = 2 if current and desired else 1
                cost = slot_capital * transition_cost_bps / 10_000.0 * multiplier
                daily[day] -= cost
                symbol_pnl[column] -= cost
                switching_cost += cost
                transitions += multiplier
                states[column] = desired
                ages[column] = 0
            if states[column]:
                if np.isfinite(spreads[day, column]):
                    funding = leg_notional * float(states[column]) * spreads[day, column]
                    daily[day] += funding
                    symbol_pnl[column] += funding
                    gross_funding += funding
                    active_symbol_days += 1
                ages[column] += 1
    for column in np.flatnonzero(states):
        cost = slot_capital * transition_cost_bps / 10_000.0
        daily[-1] -= cost
        symbol_pnl[column] -= cost
        switching_cost += cost
        transitions += 1
    metrics = _path_metrics(
        daily,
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


def run(binance_cache: Path, bybit_root: Path, output: Path | None) -> dict[str, object]:
    days, symbols, spreads, metadata = load_spreads(
        binance_cache=binance_cache, bybit_root=bybit_root
    )
    baseline = [
        simulate(
            days=days,
            symbols=symbols,
            spreads=spreads,
            config=config,
            transition_cost_bps=18.0,
        )
        for config in config_space()
    ]
    baseline.sort(key=lambda row: float(row["metrics"]["net_pnl"]), reverse=True)
    best_config = ScreenConfig(**baseline[0]["parameters"])
    adverse = simulate(
        days=days,
        symbols=symbols,
        spreads=spreads,
        config=best_config,
        transition_cost_bps=25.0,
    )
    inverted = simulate(
        days=days,
        symbols=symbols,
        spreads=spreads,
        config=best_config,
        transition_cost_bps=18.0,
        invert=True,
    )
    rng = np.random.default_rng(CONTROL_SEED)
    permuted = spreads.copy()
    for column in range(permuted.shape[1]):
        finite = np.flatnonzero(np.isfinite(permuted[:, column]))
        permuted[finite, column] = permuted[rng.permutation(finite), column]
    placebo = simulate(
        days=days,
        symbols=symbols,
        spreads=permuted,
        config=best_config,
        transition_cost_bps=18.0,
    )
    positive_baseline = sum(float(row["metrics"]["net_pnl"]) > 0 for row in baseline)
    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT_SCREEN",
        "lineage_id": "M03-LINEAGE-003-CROSS-VENUE-FUNDING",
        "mechanism": "lagged Binance-Bybit settled funding spread persistence",
        "metadata": metadata,
        "symbols": symbols.tolist(),
        "research_budget": {
            "configurations": len(baseline),
            "lookbacks_days": [1, 3, 7],
            "minimum_holds_days": [1, 3, 7],
            "thresholds_bps_per_day": [0.0, 2.0, 5.0],
            "weights_optimized": False,
        },
        "cost_contract": {
            "baseline_transition_bps": 18.0,
            "baseline_flip_bps": 36.0,
            "adverse_transition_bps": 25.0,
            "adverse_flip_bps": 50.0,
        },
        "positive_baseline_configurations": positive_baseline,
        "best": baseline[0],
        "adverse_cost_best": adverse,
        "negative_controls": {
            "inverted_best": inverted,
            "time_permuted_best": placebo,
            "permutation_seed": CONTROL_SEED,
        },
        "surface": baseline,
        "screen_passed": (
            positive_baseline >= 6
            and float(baseline[0]["metrics"]["net_pnl"]) > 0
            and float(adverse["metrics"]["net_pnl"]) > 0
            and float(baseline[0]["metrics"]["leave_best_symbol_pnl"]) > 0
            and float(baseline[0]["metrics"]["leave_best_month_pnl"]) > 0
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
    parser.add_argument(
        "--binance-cache",
        type=Path,
        default=Path("data/derived/m02_lineage_002/train_daily.npz"),
    )
    parser.add_argument("--bybit-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.binance_cache, args.bybit_root, args.output)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
