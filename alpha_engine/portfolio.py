"""Frozen DEVELOPMENT portfolio evaluation for MISSION-02.

The portfolio deliberately uses equal capital across three economically
different cross-sectional sleeves.  Capital is assigned before order sizing so
impact and capacity are evaluated on the orders the combined system would
actually submit.  Coincident orders are not netted, which remains conservative.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path

import numpy as np

from .core import ExecutionConfig
from .multi_horizon import Candidate, REFERENCE_CAPITAL, simulate


PORTFOLIO_ID = "M02-MH-PORTFOLIO-001"
BOOTSTRAP_SEED = 20260801
BOOTSTRAP_DRAWS = 5_000
BOOTSTRAP_BLOCK_DAYS = 14
CONTROL_SEED = 20260803
SLEEVES = {
    "cross_sectional_momentum": Candidate(
        "XS_MOMENTUM", "MOMENTUM", 7, 14, 2
    ),
    "cross_sectional_carry": Candidate("XS_CARRY", "CARRY", 28, 14, 2),
    "cross_sectional_taker_flow": Candidate(
        "XS_FLOW_SURPRISE", "FLOW_SURPRISE", 7, 14, 2
    ),
}
WEIGHTS = {name: 1.0 / len(SLEEVES) for name in SLEEVES}


BASELINE_COSTS = ExecutionConfig(
    fee_bps=5.5,
    half_spread_bps=1.0,
    slippage_bps=1.5,
    impact_coefficient=1.0,
    participation_cap=0.02,
    latency_bars=3,
)
ADVERSE_COSTS = ExecutionConfig(
    fee_bps=7.0,
    half_spread_bps=2.0,
    slippage_bps=3.0,
    impact_coefficient=2.0,
    participation_cap=0.02,
    latency_bars=3,
)
ZERO_COSTS = ExecutionConfig(
    fee_bps=0.0,
    half_spread_bps=0.0,
    slippage_bps=0.0,
    impact_coefficient=0.0,
    participation_cap=0.02,
    latency_bars=3,
)


SELECTION_FLOORS = {
    "net_return_fraction": {"op": ">=", "value": 0.05},
    "annualized_return_fraction": {"op": ">=", "value": 0.05},
    "max_drawdown_fraction": {"op": "<=", "value": 0.15},
    "daily_sharpe_zero_rate": {"op": ">=", "value": 0.70},
    "daily_profit_factor": {"op": ">=", "value": 1.05},
    "positive_chronological_halves": {"op": "==", "value": 2},
    "positive_quarters_fraction": {"op": ">=", "value": 0.75},
    "leave_best_month_pnl": {"op": ">", "value": 0.0},
    "leave_best_symbol_pnl": {"op": ">", "value": 0.0},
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


def _group_sum(labels: np.ndarray, values: np.ndarray) -> dict[str, float]:
    unique, inverse = np.unique(labels, return_inverse=True)
    totals = np.bincount(inverse, weights=values)
    return {str(label): float(value) for label, value in zip(unique, totals)}


def _path_metrics(
    daily: np.ndarray,
    day_ms: np.ndarray,
    reference_capital: float,
    symbol_pnl: dict[str, float],
) -> dict[str, object]:
    days = day_ms.astype("datetime64[ms]").astype("datetime64[D]")
    years = days.astype("datetime64[Y]").astype(str)
    months = days.astype("datetime64[M]").astype(str)
    year_number = days.astype("datetime64[Y]").astype(np.int64) + 1970
    month_number = days.astype("datetime64[M]").astype(np.int64) % 12
    quarters = np.asarray(
        [f"{year}-Q{month // 3 + 1}" for year, month in zip(year_number, month_number)]
    )
    by_year = _group_sum(years, daily)
    by_month = _group_sum(months, daily)
    by_quarter = _group_sum(quarters, daily)
    cumulative = np.concatenate(([0.0], np.cumsum(daily)))
    drawdown = float(np.max(np.maximum.accumulate(cumulative) - cumulative))
    net = float(daily.sum())
    span_years = max(1.0 / 365.25, float((days[-1] - days[0]).astype(int) + 1) / 365.25)
    annual_return = net / reference_capital / span_years
    annual_volatility = float(np.std(daily, ddof=0) * np.sqrt(365.25) / reference_capital)
    gross_profit = float(daily[daily > 0].sum())
    gross_loss = float(-daily[daily < 0].sum())
    worst_count = max(1, int(np.ceil(0.025 * daily.size)))
    midpoint = daily.size // 2
    halves = [float(daily[:midpoint].sum()), float(daily[midpoint:].sum())]
    best_symbol = max(symbol_pnl.values(), default=0.0)
    terminal_multiple = 1.0 + net / reference_capital
    return {
        "net_pnl": net,
        "net_return_fraction": net / reference_capital,
        "annualized_return_fraction": annual_return,
        "fixed_capital_equivalent_cagr": (
            terminal_multiple ** (1.0 / span_years) - 1.0
            if terminal_multiple > 0
            else None
        ),
        "annualized_volatility_fraction": annual_volatility,
        "daily_sharpe_zero_rate": (
            annual_return / annual_volatility if annual_volatility > 0 else None
        ),
        "daily_profit_factor": gross_profit / gross_loss if gross_loss > 0 else None,
        "max_drawdown": drawdown,
        "max_drawdown_fraction": drawdown / reference_capital,
        "expected_shortfall_975_daily_fraction": float(
            max(0.0, -np.mean(np.sort(daily)[:worst_count]) / reference_capital)
        ),
        "chronological_halves_pnl": halves,
        "positive_chronological_halves": sum(value > 0 for value in halves),
        "pnl_by_year": by_year,
        "positive_years": sum(value > 0 for value in by_year.values()),
        "years_observed": len(by_year),
        "positive_quarters": sum(value > 0 for value in by_quarter.values()),
        "quarters_observed": len(by_quarter),
        "positive_quarters_fraction": (
            sum(value > 0 for value in by_quarter.values()) / len(by_quarter)
        ),
        "positive_months": sum(value > 0 for value in by_month.values()),
        "months_observed": len(by_month),
        "positive_months_fraction": (
            sum(value > 0 for value in by_month.values()) / len(by_month)
        ),
        "leave_best_month_pnl": net - max(by_month.values(), default=0.0),
        "worst_month_pnl": min(by_month.values(), default=0.0),
        "pnl_by_symbol": dict(sorted(symbol_pnl.items())),
        "leave_best_symbol_pnl": net - best_symbol,
        "max_single_symbol_share": best_symbol / net if net > 0 else None,
    }


def _block_bootstrap(daily: np.ndarray) -> dict[str, float | int]:
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    blocks = int(np.ceil(daily.size / BOOTSTRAP_BLOCK_DAYS))
    final_pnl = np.empty(BOOTSTRAP_DRAWS, dtype=np.float64)
    max_drawdown = np.empty(BOOTSTRAP_DRAWS, dtype=np.float64)
    offsets = np.arange(BOOTSTRAP_BLOCK_DAYS)
    for draw in range(BOOTSTRAP_DRAWS):
        starts = rng.integers(0, daily.size, size=blocks)
        indices = (starts[:, None] + offsets[None, :]) % daily.size
        sample = daily[indices.ravel()[: daily.size]]
        curve = np.concatenate(([0.0], np.cumsum(sample)))
        final_pnl[draw] = curve[-1]
        max_drawdown[draw] = np.max(np.maximum.accumulate(curve) - curve)
    return {
        "seed": BOOTSTRAP_SEED,
        "draws": BOOTSTRAP_DRAWS,
        "circular_block_days": BOOTSTRAP_BLOCK_DAYS,
        "probability_net_positive": float(np.mean(final_pnl > 0)),
        "p05_net_pnl": float(np.quantile(final_pnl, 0.05)),
        "p50_net_pnl": float(np.quantile(final_pnl, 0.50)),
        "p95_max_drawdown": float(np.quantile(max_drawdown, 0.95)),
        "probability_drawdown_over_50pct": float(
            np.mean(max_drawdown > 0.50 * REFERENCE_CAPITAL)
        ),
    }


def evaluate(
    cache: Path,
    *,
    reference_capital: float = REFERENCE_CAPITAL,
    execution_config: ExecutionConfig = BASELINE_COSTS,
    bootstrap: bool = False,
    ledger_output: list[dict[str, object]] | None = None,
) -> tuple[dict[str, object], np.ndarray]:
    with np.load(cache, allow_pickle=False) as source:
        data = {key: source[key] for key in source.files}
    portfolio_path = np.zeros(data["day_ms"].size, dtype=np.float64)
    combined_symbol_pnl: dict[str, float] = {}
    components: dict[str, object] = {}
    capacity_breaches = 0
    annualized_turnover = 0.0
    for name, candidate in SLEEVES.items():
        path = np.zeros_like(portfolio_path)
        weight = WEIGHTS[name]
        sleeve_capital = reference_capital * weight
        ledger_start = len(ledger_output) if ledger_output is not None else 0
        row = simulate(
            candidate,
            data,
            path,
            execution_config=execution_config,
            reference_capital=sleeve_capital,
            ledger_output=ledger_output,
        )
        if ledger_output is not None:
            for ledger_row in ledger_output[ledger_start:]:
                ledger_row["sleeve"] = name
        portfolio_path += path
        annualized_turnover += weight * float(
            row["execution"]["annualized_turnover_fraction"]
        )
        capacity_breaches += int(row["execution"]["capacity_breaches"])
        for symbol, pnl in row["stability"]["pnl_by_symbol"].items():
            combined_symbol_pnl[symbol] = (
                combined_symbol_pnl.get(symbol, 0.0) + float(pnl)
            )
        components[name] = {
            "weight": weight,
            "sleeve_reference_capital": sleeve_capital,
            "candidate_id": row["candidate_id"],
            "candidate_hash": row["candidate_hash"],
            "parameters": row["parameters"],
            "net_pnl": row["metrics"]["net_pnl"],
            "max_drawdown": row["metrics"]["max_drawdown"],
            "capacity_breaches": row["execution"]["capacity_breaches"],
            "data_invalid_exits": row["execution"]["data_invalid_exits"],
        }
    metrics = _path_metrics(
        portfolio_path, data["day_ms"], reference_capital, combined_symbol_pnl
    )
    result: dict[str, object] = {
        "portfolio_id": PORTFOLIO_ID,
        "phase": "DEVELOPMENT",
        "dataset": "b24_multiyear_c5837d35e1ebe8836e05:TRAIN_ONLY",
        "cache_sha256": _sha256(cache),
        "reference_capital": reference_capital,
        "gross_fraction": 0.50,
        "leverage": False,
        "weights": WEIGHTS,
        "components": components,
        "execution_config": {
            "fee_bps": execution_config.fee_bps,
            "half_spread_bps": execution_config.half_spread_bps,
            "slippage_bps": execution_config.slippage_bps,
            "impact_coefficient": execution_config.impact_coefficient,
            "participation_cap": execution_config.participation_cap,
            "latency_bars": execution_config.latency_bars,
        },
        "metrics": metrics,
        "annualized_turnover_fraction": annualized_turnover,
        "capacity_breaches": capacity_breaches,
        "sealed_files_opened": 0,
        "confirmation_opened": False,
        "independent_cross_agent_reproduction": "PENDING",
    }
    if bootstrap:
        result["block_bootstrap"] = _block_bootstrap(portfolio_path)
    return result, portfolio_path


def _control_report(cache: Path) -> dict[str, object]:
    with np.load(cache, allow_pickle=False) as source:
        data = {key: source[key] for key in source.files}
    sleeve_capital = REFERENCE_CAPITAL / 3.0
    inverse_specs = {
        "momentum_inverted": Candidate("CONTROL", "REVERSAL", 7, 14, 2),
        "carry_inverted": Candidate("CONTROL", "CARRY_REVERSED", 28, 14, 2),
        "taker_flow_inverted": Candidate(
            "CONTROL", "FLOW_SURPRISE_REVERSED", 7, 14, 2
        ),
    }
    inverse_path = np.zeros(data["day_ms"].size, dtype=np.float64)
    controls: dict[str, object] = {}
    for name, candidate in inverse_specs.items():
        path = np.zeros_like(inverse_path)
        row = simulate(candidate, data, path, reference_capital=sleeve_capital)
        inverse_path += path
        controls[name] = {
            "candidate_hash": row["candidate_hash"],
            "net_pnl": row["metrics"]["net_pnl"],
            "net_return_on_sleeve_fraction": row["metrics"]["net_return_fraction"],
            "profit_factor": row["metrics"]["profit_factor"],
            "positive_years": row["stability"]["years_positive"],
            "chronological_halves_pnl": row["metrics"]["chronological_halves_pnl"],
        }
    inverse_metrics = _path_metrics(
        inverse_path, data["day_ms"], REFERENCE_CAPITAL, {}
    )
    rng = np.random.default_rng(CONTROL_SEED)
    placebo_data = dict(data)
    permuted_flow = data["taker_imbalance"].copy()
    for column in range(permuted_flow.shape[1]):
        finite = np.flatnonzero(np.isfinite(permuted_flow[:, column]))
        permuted_flow[finite, column] = permuted_flow[
            rng.permutation(finite), column
        ]
    placebo_data["taker_imbalance"] = permuted_flow
    placebo = simulate(
        SLEEVES["cross_sectional_taker_flow"],
        placebo_data,
        reference_capital=sleeve_capital,
    )
    return {
        "seed": CONTROL_SEED,
        "inverted_sleeves": controls,
        "equal_weight_inverted_portfolio": {
            "net_pnl": inverse_metrics["net_pnl"],
            "net_return_fraction": inverse_metrics["net_return_fraction"],
            "daily_sharpe_zero_rate": inverse_metrics["daily_sharpe_zero_rate"],
            "max_drawdown_fraction": inverse_metrics["max_drawdown_fraction"],
            "positive_years": inverse_metrics["positive_years"],
        },
        "time_permuted_taker_flow": {
            "candidate_hash": placebo["candidate_hash"],
            "net_pnl": placebo["metrics"]["net_pnl"],
            "net_return_on_sleeve_fraction": placebo["metrics"][
                "net_return_fraction"
            ],
            "profit_factor": placebo["metrics"]["profit_factor"],
            "positive_years": placebo["stability"]["years_positive"],
        },
    }


def development_report(
    cache: Path, ledger_path: Path | None = None
) -> dict[str, object]:
    ledger: list[dict[str, object]] | None = [] if ledger_path else None
    baseline, _ = evaluate(cache, bootstrap=True, ledger_output=ledger)
    adverse, _ = evaluate(cache, execution_config=ADVERSE_COSTS)
    zero_cost, _ = evaluate(cache, execution_config=ZERO_COSTS)
    capacity_curve: dict[str, object] = {}
    for capital in (100_000.0, 250_000.0, 500_000.0):
        row, _ = evaluate(cache, reference_capital=capital)
        capacity_curve[str(int(capital))] = {
            "net_pnl": row["metrics"]["net_pnl"],
            "net_return_fraction": row["metrics"]["net_return_fraction"],
            "max_drawdown_fraction": row["metrics"]["max_drawdown_fraction"],
            "capacity_breaches": row["capacity_breaches"],
            "annualized_turnover_fraction": row["annualized_turnover_fraction"],
        }
    baseline["adverse_cost_stress"] = {
        "execution_config": adverse["execution_config"],
        "net_pnl": adverse["metrics"]["net_pnl"],
        "net_return_fraction": adverse["metrics"]["net_return_fraction"],
        "max_drawdown_fraction": adverse["metrics"]["max_drawdown_fraction"],
        "capacity_breaches": adverse["capacity_breaches"],
    }
    baseline["zero_cost_counterfactual"] = {
        "net_pnl": zero_cost["metrics"]["net_pnl"],
        "net_return_fraction": zero_cost["metrics"]["net_return_fraction"],
        "baseline_cost_drag_pnl": (
            zero_cost["metrics"]["net_pnl"] - baseline["metrics"]["net_pnl"]
        ),
    }
    baseline["negative_controls"] = _control_report(cache)
    baseline["capacity_curve"] = capacity_curve
    baseline["selection_floors_frozen_before_open"] = SELECTION_FLOORS
    baseline["research_budget"] = {
        "candidate_configurations": 228,
        "families": 8,
        "weights_optimized": False,
    }
    if ledger_path is not None and ledger is not None:
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with ledger_path.open("wb") as raw:
            with gzip.GzipFile(
                filename="", mode="wb", fileobj=raw, mtime=0
            ) as compressed:
                with io.TextIOWrapper(
                    compressed, encoding="utf-8", newline="\n"
                ) as handle:
                    for row in ledger:
                        handle.write(
                            json.dumps(row, sort_keys=True, separators=(",", ":"))
                        )
                        handle.write("\n")
        ledger_net = float(sum(float(row["net_pnl"]) for row in ledger))
        if abs(ledger_net - float(baseline["metrics"]["net_pnl"])) > 1e-6:
            raise AssertionError("portfolio ledger does not reconcile")
        baseline["ledger_manifest"] = {
            "path": ledger_path.as_posix(),
            "sha256": _sha256(ledger_path),
            "rows": len(ledger),
            "net_pnl": ledger_net,
            "reconciled": True,
            "versioned": False,
        }
    return baseline


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--cache", type=Path, default=Path("data/derived/b24/train_daily.npz")
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--ledger-output",
        type=Path,
        default=Path("artifacts/ledgers/m02_development_portfolio.jsonl.gz"),
    )
    args = parser.parse_args()
    result = development_report(args.cache, args.ledger_output)
    encoded = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded, encoding="utf-8")
    print(encoded, end="")


if __name__ == "__main__":
    main()
