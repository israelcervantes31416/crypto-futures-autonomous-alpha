"""Immutable-candidate neighborhood falsification for Lineage-007."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .lineage_005_carry_replay import _sha256
from .lineage_006_binance_replay import load_panel
from .lineage_007_funding_hysteresis import (
    DEVELOPMENT_START_MS,
    simulate_hysteresis,
)


EXPECTED_CANDIDATE_RESULT_SHA256 = (
    "7310617854ffd01e2ca91ae7ab6d417544ac7d317a5eb9f90f4e670dba86bcaf"
)
SCENARIOS = (
    {
        "name": "horizon_14d_scaled",
        "lookback_days": 14,
        "entry_trailing_funding": 0.0036,
        "exit_trailing_funding": 0.0018,
        "transition_cost_bps": 18.0,
        "funding_sweep_cost_bps": 25.0,
        "signal_delay_days": 0,
    },
    {
        "name": "horizon_56d_scaled",
        "lookback_days": 56,
        "entry_trailing_funding": 0.0144,
        "exit_trailing_funding": 0.0072,
        "transition_cost_bps": 18.0,
        "funding_sweep_cost_bps": 25.0,
        "signal_delay_days": 0,
    },
    {
        "name": "thresholds_75pct",
        "lookback_days": 28,
        "entry_trailing_funding": 0.0054,
        "exit_trailing_funding": 0.0027,
        "transition_cost_bps": 18.0,
        "funding_sweep_cost_bps": 25.0,
        "signal_delay_days": 0,
    },
    {
        "name": "thresholds_125pct",
        "lookback_days": 28,
        "entry_trailing_funding": 0.0090,
        "exit_trailing_funding": 0.0045,
        "transition_cost_bps": 18.0,
        "funding_sweep_cost_bps": 25.0,
        "signal_delay_days": 0,
    },
    {
        "name": "signal_delay_one_day",
        "lookback_days": 28,
        "entry_trailing_funding": 0.0072,
        "exit_trailing_funding": 0.0036,
        "transition_cost_bps": 18.0,
        "funding_sweep_cost_bps": 25.0,
        "signal_delay_days": 1,
    },
    {
        "name": "extreme_friction",
        "lookback_days": 28,
        "entry_trailing_funding": 0.0072,
        "exit_trailing_funding": 0.0036,
        "transition_cost_bps": 50.0,
        "funding_sweep_cost_bps": 100.0,
        "signal_delay_days": 0,
    },
)


def _scenario(
    days: np.ndarray,
    symbols: np.ndarray,
    panel: dict[str, np.ndarray],
    contract: dict[str, object],
) -> dict[str, object]:
    arguments = {key: value for key, value in contract.items() if key != "name"}
    baseline, _ = simulate_hysteresis(
        days=days, symbols=symbols, panel=panel, funding_multiplier=1.0, **arguments
    )
    inverted, _ = simulate_hysteresis(
        days=days, symbols=symbols, panel=panel, funding_multiplier=-1.0, **arguments
    )
    metrics = baseline["metrics"]
    passed = (
        float(metrics["net_pnl"]) > 0.0
        and int(metrics["positive_chronological_halves"]) == 2
        and float(inverted["metrics"]["net_pnl"]) < 0.0
    )
    return {
        "name": contract["name"],
        "contract": arguments,
        "net_pnl": float(metrics["net_pnl"]),
        "chronological_halves_pnl": metrics["chronological_halves_pnl"],
        "inverted_funding_net_pnl": float(inverted["metrics"]["net_pnl"]),
        "active_symbol_days": int(baseline["activity"]["active_symbol_days"]),
        "passed": passed,
    }


def run(
    static_root: Path,
    funding_root: Path,
    candidate_result: Path,
    output: Path | None,
) -> dict[str, object]:
    if _sha256(candidate_result) != EXPECTED_CANDIDATE_RESULT_SHA256:
        raise ValueError("Lineage-007 immutable candidate checksum mismatch")
    authoritative = json.loads(candidate_result.read_text(encoding="utf-8"))
    days, symbols, panel, metadata = load_panel(
        static_root, funding_root, replay_start_ms=DEVELOPMENT_START_MS
    )
    default, _ = simulate_hysteresis(
        days=days,
        symbols=symbols,
        panel=panel,
        transition_cost_bps=18.0,
        funding_sweep_cost_bps=25.0,
    )
    authoritative_net = float(authoritative["baseline"]["metrics"]["net_pnl"])
    deterministic_match = np.isclose(
        float(default["metrics"]["net_pnl"]), authoritative_net, rtol=0.0, atol=1e-8
    )
    scenarios = [_scenario(days, symbols, panel, row) for row in SCENARIOS]
    passed = bool(deterministic_match) and all(bool(row["passed"]) for row in scenarios)
    result = {
        "schema_version": "1.0",
        "phase": "DEVELOPMENT_PRE_FREEZE_FALSIFICATION",
        "lineage_id": "M03-LINEAGE-007-CAUSAL-FUNDING-HYSTERESIS",
        "candidate_result_sha256": EXPECTED_CANDIDATE_RESULT_SHA256,
        "candidate_parameters_changed": False,
        "scenario_selection_allowed": False,
        "metadata": metadata,
        "deterministic_candidate_recomputation": {
            "authoritative_net_pnl": authoritative_net,
            "recomputed_net_pnl": float(default["metrics"]["net_pnl"]),
            "passed": bool(deterministic_match),
        },
        "scenarios": scenarios,
        "robustness_screen_passed": passed,
        "qualification_status": (
            "FREEZE_ENGINEERING_ALLOWED" if passed else "NO_FREEZE_RETURN_TO_DEVELOPMENT"
        ),
        "sealed_files_opened": 0,
        "credentials_used": False,
        "order_endpoints_used": False,
        "mainnet_execution_used": False,
        "b10_test_confirmation": "SEALED_UNOPENED",
        "independent_cross_agent_reproduction": "PENDING",
    }
    if output:
        if output.exists():
            raise FileExistsError(f"Lineage-007 robustness result exists: {output}")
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
    parser.add_argument("--candidate-result", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            run(args.static_root, args.funding_root, args.candidate_result, args.output),
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
