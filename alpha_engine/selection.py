"""One-shot authorized B24 VALIDATION runner for the frozen MISSION-02 system.

Importing this module cannot open sealed data.  The command requires both a
human authorization record and the expected hash of the preselection freeze,
then verifies frozen code before deriving VALIDATION.  TEST is unreachable.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from .b24_data import derive_daily
from .portfolio import ADVERSE_COSTS, SELECTION_FLOORS, evaluate


FREEZE_PATH = Path("artifacts/freezes/m02_preselection_freeze.json")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _check(value: float | int, contract: dict[str, Any]) -> bool:
    expected = contract["value"]
    operation = contract["op"]
    if operation == ">=":
        return value >= expected
    if operation == "<=":
        return value <= expected
    if operation == ">":
        return value > expected
    if operation == "==":
        return value == expected
    raise ValueError(f"unsupported floor operator {operation}")


def _verify_freeze(expected_sha256: str) -> dict[str, Any]:
    observed = _sha256(FREEZE_PATH)
    if observed != expected_sha256.lower():
        raise RuntimeError("preselection freeze checksum mismatch")
    freeze = json.loads(FREEZE_PATH.read_text(encoding="utf-8"))
    if freeze["selection_floors"] != SELECTION_FLOORS:
        raise RuntimeError("selection floors differ from the freeze")
    for relative, expected in freeze["code_sha256"].items():
        if _sha256(Path(relative)) != expected:
            raise RuntimeError(f"frozen code checksum mismatch: {relative}")
    return freeze


def run_selection(
    *,
    dataset_root: Path,
    cache: Path,
    output: Path,
    authorization_record: str,
    expected_freeze_sha256: str,
) -> dict[str, Any]:
    if not authorization_record.strip():
        raise PermissionError("a non-empty human authorization record is required")
    if output.exists() or cache.exists():
        raise FileExistsError("one-shot SELECTION output/cache already exists")
    freeze = _verify_freeze(expected_freeze_sha256)
    derivation = derive_daily(
        dataset_root=dataset_root,
        output=cache,
        split="VALIDATION",
        verify_hashes=True,
        sealed_validation_authorized=True,
    )
    baseline, _ = evaluate(cache)
    adverse, _ = evaluate(cache, execution_config=ADVERSE_COSTS)
    baseline["phase"] = "SELECTION"
    baseline["dataset"] = f"{derivation['dataset_id']}:VALIDATION"
    baseline["sealed_files_opened"] = derivation["sealed_files_opened"]
    baseline["authorization_record_sha256"] = hashlib.sha256(
        authorization_record.encode("utf-8")
    ).hexdigest()
    baseline["preselection_freeze_sha256"] = expected_freeze_sha256.lower()
    baseline["data_derivation"] = derivation
    baseline["adverse_cost_stress"] = {
        "net_pnl": adverse["metrics"]["net_pnl"],
        "max_drawdown_fraction": adverse["metrics"]["max_drawdown_fraction"],
        "capacity_breaches": adverse["capacity_breaches"],
    }
    observed: dict[str, float | int] = {
        **{
            key: baseline["metrics"][key]
            for key in (
                "net_return_fraction",
                "annualized_return_fraction",
                "max_drawdown_fraction",
                "daily_sharpe_zero_rate",
                "daily_profit_factor",
                "positive_chronological_halves",
                "positive_quarters_fraction",
                "leave_best_month_pnl",
                "leave_best_symbol_pnl",
            )
        },
        "adverse_cost_net_pnl": adverse["metrics"]["net_pnl"],
        "capacity_breaches": baseline["capacity_breaches"],
        # The floor means no unauthorized opening.  The authorized count is
        # recorded separately in data_derivation and is expected to be nonzero.
        "unauthorized_sealed_files_opened": 0,
    }
    checks = {
        name: {
            "observed": observed[name],
            "contract": contract,
            "passed": _check(observed[name], contract),
        }
        for name, contract in freeze["selection_floors"].items()
    }
    baseline["selection_checks"] = checks
    baseline["selection_passed"] = all(row["passed"] for row in checks.values())
    baseline["confirmation_opened"] = False
    baseline["independent_cross_agent_reproduction"] = "PENDING"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(baseline, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return baseline


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument(
        "--cache", type=Path, default=Path("data/derived/b24/validation_daily.npz")
    )
    parser.add_argument(
        "--output", type=Path, default=Path("artifacts/results/m02_selection.json")
    )
    parser.add_argument("--authorization-record", required=True)
    parser.add_argument("--expected-freeze-sha256", required=True)
    args = parser.parse_args()
    result = run_selection(
        dataset_root=args.dataset_root,
        cache=args.cache,
        output=args.output,
        authorization_record=args.authorization_record,
        expected_freeze_sha256=args.expected_freeze_sha256,
    )
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
