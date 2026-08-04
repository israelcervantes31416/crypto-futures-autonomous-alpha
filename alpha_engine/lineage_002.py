"""Evaluation contract for M02 lineage-002 idiosyncratic trend."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path

import numpy as np

from .multi_horizon import Candidate, REFERENCE_CAPITAL, simulate
from .portfolio import ADVERSE_COSTS, BASELINE_COSTS, _block_bootstrap, _path_metrics


LINEAGE_ID = "M02-LINEAGE-002-IDIO-TREND"
CANDIDATE = Candidate("XS_QUALITY_TREND", "IDIO_TREND", 14, 14, 4)
RANDOM_CONTROL_SEEDS = tuple(range(20260900, 20260920))
SELECTION_FLOORS = {
    "net_pnl": {"op": ">", "value": 0.0},
    "annualized_return_fraction": {"op": ">=", "value": 0.08},
    "max_drawdown_fraction": {"op": "<=", "value": 0.10},
    "daily_sharpe_zero_rate": {"op": ">=", "value": 0.75},
    "daily_profit_factor": {"op": ">=", "value": 1.10},
    "positive_chronological_halves": {"op": "==", "value": 2},
    "positive_months_fraction": {"op": ">=", "value": 0.50},
    "leave_best_month_pnl": {"op": ">", "value": 0.0},
    "leave_best_symbol_pnl": {"op": ">", "value": 0.0},
    "max_single_symbol_share": {"op": "<=", "value": 0.35},
    "adverse_cost_net_pnl": {"op": ">", "value": 0.0},
    "capacity_breaches": {"op": "==", "value": 0},
    "unauthorized_sealed_files_opened": {"op": "==", "value": 0},
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load(cache: Path) -> dict[str, np.ndarray]:
    with np.load(cache, allow_pickle=False) as source:
        return {key: source[key] for key in source.files}


def evaluate_data(
    data: dict[str, np.ndarray],
    *,
    reference_capital: float = REFERENCE_CAPITAL,
    execution_config=BASELINE_COSTS,
    evaluation_start_ms: int | None = None,
    ledger_output: list[dict[str, object]] | None = None,
) -> tuple[dict[str, object], np.ndarray]:
    path = np.zeros(data["day_ms"].size, dtype=np.float64)
    row = simulate(
        CANDIDATE,
        data,
        path,
        execution_config=execution_config,
        reference_capital=reference_capital,
        ledger_output=ledger_output,
    )
    mask = (
        np.ones(path.size, dtype=np.bool_)
        if evaluation_start_ms is None
        else data["day_ms"] >= evaluation_start_ms
    )
    metrics = _path_metrics(
        path[mask],
        data["day_ms"][mask],
        reference_capital,
        row["stability"]["pnl_by_symbol"],
    )
    result = {
        "lineage_id": LINEAGE_ID,
        "candidate_id": row["candidate_id"],
        "candidate_hash": row["candidate_hash"],
        "parameters": row["parameters"],
        "reference_capital": reference_capital,
        "gross_fraction": CANDIDATE.gross_fraction,
        "leverage": False,
        "execution_config": {
            "fee_bps": execution_config.fee_bps,
            "half_spread_bps": execution_config.half_spread_bps,
            "slippage_bps": execution_config.slippage_bps,
            "impact_coefficient": execution_config.impact_coefficient,
            "participation_cap": execution_config.participation_cap,
            "latency_bars": execution_config.latency_bars,
        },
        "metrics": metrics,
        "campaign_profit_factor": row["metrics"]["profit_factor"],
        "annualized_turnover_fraction": row["execution"][
            "annualized_turnover_fraction"
        ],
        "capacity_breaches": row["execution"]["capacity_breaches"],
        "capacity_scaled_entries": row["execution"]["capacity_scaled_entries"],
        "realized_capacity_scaled_entries": row["execution"][
            "realized_capacity_scaled_entries"
        ],
        "data_invalid_exits": row["execution"]["data_invalid_exits"],
    }
    return result, path[mask]


def evaluate(
    cache: Path,
    **kwargs,
) -> tuple[dict[str, object], np.ndarray]:
    return evaluate_data(_load(cache), **kwargs)


def _write_ledger(path: Path, rows: list[dict[str, object]]) -> dict[str, object]:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="\n") as handle:
                for row in rows:
                    handle.write(json.dumps(row, sort_keys=True, separators=(",", ":")))
                    handle.write("\n")
    return {
        "path": path.as_posix(),
        "sha256": _sha256(path),
        "rows": len(rows),
        "net_pnl": float(sum(float(row["net_pnl"]) for row in rows)),
        "versioned": False,
    }


def development_report(
    cache: Path, b24_cache: Path, ledger_path: Path | None = None
) -> dict[str, object]:
    data = _load(cache)
    ledger: list[dict[str, object]] | None = [] if ledger_path else None
    baseline, path = evaluate_data(data, ledger_output=ledger)
    adverse, _ = evaluate_data(data, execution_config=ADVERSE_COSTS)
    capacity: dict[str, object] = {}
    for capital in (100_000.0, 250_000.0, 500_000.0):
        row, _ = evaluate_data(data, reference_capital=capital)
        capacity[str(int(capital))] = {
            "net_pnl": row["metrics"]["net_pnl"],
            "net_return_fraction": row["metrics"]["net_return_fraction"],
            "max_drawdown_fraction": row["metrics"]["max_drawdown_fraction"],
            "capacity_breaches": row["capacity_breaches"],
        }
    with np.load(b24_cache, allow_pickle=False) as source:
        b24_symbols = {str(value) for value in source["symbols"]}
    common = {key: value.copy() for key, value in data.items()}
    excluded = [
        column
        for column, symbol in enumerate(common["symbols"])
        if str(symbol) not in b24_symbols
    ]
    common["membership"][:, excluded] = False
    ablation, _ = evaluate_data(common)
    inverted = simulate(
        Candidate("CONTROL", "IDIO_TREND_REVERSED", 14, 14, 4), data
    )
    random_rows: list[dict[str, object]] = []
    for seed in RANDOM_CONTROL_SEEDS:
        row = simulate(Candidate("CONTROL", f"RANDOM_{seed}", 14, 14, 4), data)
        random_rows.append(
            {
                "seed": seed,
                "net_pnl": row["metrics"]["net_pnl"],
                "profit_factor": row["metrics"]["profit_factor"],
                "positive_years": row["stability"]["years_positive"],
            }
        )
    random_net = np.asarray([float(row["net_pnl"]) for row in random_rows])
    baseline.update(
        {
            "phase": "DEVELOPMENT",
            "dataset": "m02_lineage_002_b24train_b10train",
            "cache_sha256": _sha256(cache),
            "sealed_files_opened": 0,
            "b24_validation_policy": "CONSUMED_PROHIBITED_NOT_READ",
            "b24_test_confirmation": "SEALED_UNOPENED",
            "b10_validation": "SEALED_UNOPENED",
            "b10_test_confirmation": "SEALED_UNOPENED",
            "confirmation_opened": False,
            "independent_cross_agent_reproduction": "PENDING",
            "block_bootstrap": _block_bootstrap(path),
            "adverse_cost_stress": {
                "net_pnl": adverse["metrics"]["net_pnl"],
                "max_drawdown_fraction": adverse["metrics"][
                    "max_drawdown_fraction"
                ],
                "capacity_breaches": adverse["capacity_breaches"],
            },
            "capacity_curve": capacity,
            "common_symbol_ablation": {
                "excluded_b10_only_symbols": len(excluded),
                "net_pnl": ablation["metrics"]["net_pnl"],
                "max_drawdown_fraction": ablation["metrics"][
                    "max_drawdown_fraction"
                ],
                "leave_best_symbol_pnl": ablation["metrics"][
                    "leave_best_symbol_pnl"
                ],
                "pnl_by_year": ablation["metrics"]["pnl_by_year"],
            },
            "negative_controls": {
                "inverted": {
                    "net_pnl": inverted["metrics"]["net_pnl"],
                    "profit_factor": inverted["metrics"]["profit_factor"],
                    "positive_years": inverted["stability"]["years_positive"],
                },
                "random_rankings": {
                    "seeds": list(RANDOM_CONTROL_SEEDS),
                    "draws": len(random_rows),
                    "positive": int(np.sum(random_net > 0)),
                    "mean_net_pnl": float(np.mean(random_net)),
                    "best_net_pnl": float(np.max(random_net)),
                    "candidate_exceeds": int(
                        np.sum(float(baseline["metrics"]["net_pnl"]) > random_net)
                    ),
                    "rows": random_rows,
                },
            },
            "research_budget": {
                "quality_trend_configurations": 72,
                "random_controls": len(RANDOM_CONTROL_SEEDS),
                "weights_optimized": False,
            },
            "selection_floors_frozen_before_open": SELECTION_FLOORS,
        }
    )
    if ledger_path is not None and ledger is not None:
        ledger_manifest = _write_ledger(ledger_path, ledger)
        if abs(ledger_manifest["net_pnl"] - baseline["metrics"]["net_pnl"]) > 1e-6:
            raise AssertionError("lineage-002 ledger does not reconcile")
        ledger_manifest["reconciled"] = True
        baseline["ledger_manifest"] = ledger_manifest
    return baseline


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--cache",
        type=Path,
        default=Path("data/derived/m02_lineage_002/train_daily.npz"),
    )
    parser.add_argument(
        "--b24-cache", type=Path, default=Path("data/derived/b24/train_daily.npz")
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--ledger-output",
        type=Path,
        default=Path("artifacts/ledgers/m02_lineage_002_development.jsonl.gz"),
    )
    args = parser.parse_args()
    result = development_report(args.cache, args.b24_cache, args.ledger_output)
    encoded = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded, encoding="utf-8")
    print(encoded, end="")


if __name__ == "__main__":
    main()
