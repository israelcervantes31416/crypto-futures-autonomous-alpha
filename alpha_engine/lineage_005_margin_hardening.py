"""Predeclared margin-control grid for M03 lineage-005."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .lineage_005_carry_replay import _sha256, load_panel, simulate


INTERVALS = (7, 28, 90, 365)
MAX_PERP_LOSS_TO_MARGIN = 0.50


def economically_feasible(result: dict[str, object]) -> bool:
    metrics = result["metrics"]
    return (
        float(metrics["net_pnl"]) > 0
        and int(metrics["positive_chronological_halves"]) == 2
        and int(metrics["positive_years"]) >= 3
        and float(result["max_standalone_perpetual_loss_to_initial_margin"])
        <= MAX_PERP_LOSS_TO_MARGIN
    )


def run(
    funding_root: Path,
    kline_root: Path,
    output: Path | None,
    ledger_output: Path | None,
) -> dict[str, object]:
    days, symbols, panel, metadata = load_panel(funding_root, kline_root)
    grid: list[dict[str, object]] = []
    ledgers: dict[int, dict[str, np.ndarray]] = {}
    for interval in INTERVALS:
        baseline, ledger = simulate(
            days=days,
            symbols=symbols,
            panel=panel,
            transition_cost_bps=18.0,
            rebalance_days=interval,
        )
        adverse, _ = simulate(
            days=days,
            symbols=symbols,
            panel=panel,
            transition_cost_bps=25.0,
            rebalance_days=interval,
        )
        feasible = economically_feasible(baseline) and float(
            adverse["metrics"]["net_pnl"]
        ) > 0
        grid.append(
            {
                "rebalance_days": interval,
                "baseline": baseline,
                "adverse_cost": adverse,
                "feasible": feasible,
            }
        )
        ledgers[interval] = ledger

    feasible_rows = [row for row in grid if row["feasible"]]
    chosen = max(feasible_rows, key=lambda row: int(row["rebalance_days"])) if feasible_rows else None
    ledger_record = {
        "path": None,
        "sha256": None,
        "rows": 0,
        "reconciled": False,
        "versioned": False,
    }
    if chosen is not None and ledger_output is not None:
        if ledger_output.exists():
            raise FileExistsError(f"ledger output already exists: {ledger_output}")
        ledger_output.parent.mkdir(parents=True, exist_ok=True)
        ledger = ledgers[int(chosen["rebalance_days"])]
        np.savez_compressed(ledger_output, **ledger)
        persisted_sha = _sha256(ledger_output)
        with np.load(ledger_output, allow_pickle=False) as persisted:
            persisted_net = float(np.sum(persisted["net_pnl"]))
        expected_net = float(chosen["baseline"]["metrics"]["net_pnl"])
        if not np.isclose(persisted_net, expected_net, atol=1e-9):
            raise AssertionError("persisted margin-hardening ledger does not reconcile")
        ledger_record = {
            "path": str(ledger_output),
            "sha256": persisted_sha,
            "rows": int(ledger["net_pnl"].size),
            "reconciled": True,
            "versioned": False,
        }

    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT_MARGIN_HARDENING",
        "lineage_id": "M03-LINEAGE-005-UNCONDITIONAL-CASH-CARRY",
        "selection_rule": "LONGEST_FEASIBLE_INTERVAL_NOT_HIGHEST_PNL",
        "intervals_days": list(INTERVALS),
        "maximum_perpetual_loss_to_reset_margin": MAX_PERP_LOSS_TO_MARGIN,
        "metadata": metadata,
        "grid": grid,
        "chosen": chosen,
        "ledger": ledger_record,
        "hardening_passed": chosen is not None,
        "qualification_status": "NOT_QUALIFIED_EVENT_TIME_AND_ACCOUNT_MODEL_REQUIRED",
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
    parser.add_argument("--funding-root", type=Path, required=True)
    parser.add_argument("--kline-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--ledger-output", type=Path)
    args = parser.parse_args()
    result = run(args.funding_root, args.kline_root, args.output, args.ledger_output)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
