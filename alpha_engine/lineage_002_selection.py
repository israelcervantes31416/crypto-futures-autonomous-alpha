"""One-shot clean B10 VALIDATION runner for lineage-002 under MISSION-03."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
from pathlib import Path
from typing import Any

import numpy as np

from .b10_data import derive_b10_daily
from .lineage_002 import CANDIDATE, SELECTION_FLOORS, evaluate
from .portfolio import ADVERSE_COSTS


FREEZE_PATH = Path("artifacts/freezes/m03_lineage_002_preselection_freeze.json")
CONTEXT_WARMUP_DAYS = 90
B10_VALIDATION_START_MS = int(
    np.datetime64("2025-12-08", "ms").astype(np.int64)
)
B10_VALIDATION_END_MS_EXCLUSIVE = int(
    np.datetime64("2026-04-01", "ms").astype(np.int64)
)
CLEAN_SELECTION_START_MS = int(np.datetime64("2026-01-01", "ms").astype(np.int64))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _check(value: float | int | None, contract: dict[str, Any]) -> bool:
    if value is None or not np.isfinite(value):
        return False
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
        raise RuntimeError("lineage-002 freeze checksum mismatch")
    freeze = json.loads(FREEZE_PATH.read_text(encoding="utf-8"))
    if freeze["selection_floors"] != SELECTION_FLOORS:
        raise RuntimeError("lineage-002 selection floors differ from freeze")
    if freeze["candidate"]["candidate_hash"] != CANDIDATE.candidate_hash:
        raise RuntimeError("lineage-002 candidate differs from freeze")
    if (
        int(freeze["data"]["b10_selection_economic_start_ms"])
        != CLEAN_SELECTION_START_MS
    ):
        raise RuntimeError("clean B10 selection start differs from freeze")
    if freeze["runtime"] != {
        "python": platform.python_version(),
        "numpy": np.__version__,
    }:
        raise RuntimeError("selection runtime differs from freeze")
    for relative, expected in freeze["authority_sha256"].items():
        if _sha256(Path(relative)) != expected:
            raise RuntimeError(f"frozen authority checksum mismatch: {relative}")
    for relative, expected in freeze["code_sha256"].items():
        if _sha256(Path(relative)) != expected:
            raise RuntimeError(f"frozen code checksum mismatch: {relative}")
    mission = Path("docs/missions") / f"{freeze['mission']}.md"
    if _sha256(mission) != freeze["mission_sha256"]:
        raise RuntimeError("mission checksum mismatch")
    versioned_artifacts = {
        "artifacts/results/m02_lineage_002_development.json",
        "artifacts/results/m02_lineage_002_family_summary.json",
    }
    for relative in versioned_artifacts:
        if _sha256(Path(relative)) != freeze["artifact_sha256"][relative]:
            raise RuntimeError(f"frozen artifact checksum mismatch: {relative}")
    return freeze


def _verify_selection_inputs(
    *, freeze: dict[str, Any], root: Path, train_cache: Path
) -> None:
    data = freeze["data"]
    if _sha256(train_cache) != data["b10_train_cache_sha256"]:
        raise RuntimeError("B10 TRAIN cache checksum mismatch")
    manifest = root / "dataset" / "manifest.json"
    if _sha256(manifest) != data["b10_manifest_sha256"]:
        raise RuntimeError("B10 manifest checksum mismatch")


def build_validation_context(
    *,
    train_cache: Path,
    validation_cache: Path,
    output: Path,
    validation_source_start_ms: int = B10_VALIDATION_START_MS,
    validation_source_end_ms_exclusive: int = B10_VALIDATION_END_MS_EXCLUSIVE,
    clean_selection_start_ms: int = CLEAN_SELECTION_START_MS,
) -> dict[str, object]:
    with np.load(train_cache, allow_pickle=False) as source:
        train = {key: source[key] for key in source.files}
    with np.load(validation_cache, allow_pickle=False) as source:
        validation = {key: source[key] for key in source.files}
    if not np.array_equal(train["symbols"], validation["symbols"]):
        raise ValueError("B10 TRAIN/VALIDATION symbols differ")
    source_rows = np.flatnonzero(
        (validation["day_ms"] >= validation_source_start_ms)
        & (validation["day_ms"] < validation_source_end_ms_exclusive)
    )
    expected_source_days = (
        validation_source_end_ms_exclusive - validation_source_start_ms
    ) // 86_400_000
    expected_grid = np.arange(
        validation_source_start_ms,
        validation_source_end_ms_exclusive,
        86_400_000,
        dtype=np.int64,
    )
    if source_rows.size != expected_source_days or not np.array_equal(
        validation["day_ms"][source_rows], expected_grid
    ):
        raise ValueError("B10 VALIDATION source grid differs from frozen split")
    if not (
        validation_source_start_ms
        < clean_selection_start_ms
        < validation_source_end_ms_exclusive
    ):
        raise ValueError("clean selection start must be inside B10 VALIDATION")
    available = np.flatnonzero(train["day_ms"] < validation_source_start_ms)
    if available.size < CONTEXT_WARMUP_DAYS:
        raise ValueError("insufficient causal TRAIN warmup for B10 VALIDATION")
    warmup_rows = available[-CONTEXT_WARMUP_DAYS:]
    arrays: dict[str, np.ndarray] = {
        "day_ms": np.concatenate(
            (train["day_ms"][warmup_rows], validation["day_ms"][source_rows])
        ),
        "symbols": train["symbols"].copy(),
        "membership": np.vstack(
            (
                train["membership"][warmup_rows],
                validation["membership"][source_rows],
            )
        ),
        "trade_start_ms": np.asarray(clean_selection_start_ms, dtype=np.int64),
    }
    for key in train:
        if key in arrays or key == "symbols":
            continue
        if train[key].shape[0] != train["day_ms"].size:
            raise ValueError(f"unexpected non-daily TRAIN field: {key}")
        if validation[key].shape[0] != validation["day_ms"].size:
            raise ValueError(f"unexpected non-daily VALIDATION field: {key}")
        arrays[key] = np.vstack(
            (train[key][warmup_rows], validation[key][source_rows])
        )
    if not np.all(np.diff(arrays["day_ms"]) == 86_400_000):
        raise ValueError("B10 selection context is not daily-contiguous")
    output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output, **arrays)
    return {
        "warmup_days": CONTEXT_WARMUP_DAYS,
        "validation_start_ms": validation_source_start_ms,
        "validation_end_ms_exclusive": validation_source_end_ms_exclusive,
        "validation_cache_rows": int(validation["day_ms"].size),
        "validation_source_warmup_rows_discarded": int(
            validation["day_ms"].size - source_rows.size
        ),
        "economic_start_ms": clean_selection_start_ms,
        "overlap_warmup_days": int(
            np.sum(
                (validation["day_ms"][source_rows] >= validation_source_start_ms)
                & (validation["day_ms"][source_rows] < clean_selection_start_ms)
            )
        ),
        "economic_days": int(
            np.sum(
                (validation["day_ms"][source_rows] >= clean_selection_start_ms)
                & (
                    validation["day_ms"][source_rows]
                    < validation_source_end_ms_exclusive
                )
            )
        ),
        "overlap_policy": "CAUSAL_SIGNAL_WARMUP_NO_TRADING_NO_PNL",
        "validation_days": int(source_rows.size),
        "context_sha256": _sha256(output),
        "train_cache_sha256": _sha256(train_cache),
        "validation_cache_sha256": _sha256(validation_cache),
    }


def run_selection(
    *,
    root: Path,
    train_cache: Path,
    validation_cache: Path,
    context_cache: Path,
    output: Path,
    authorization_record: str,
    expected_freeze_sha256: str,
) -> dict[str, Any]:
    if not authorization_record.strip():
        raise PermissionError("a non-empty human authorization record is required")
    if validation_cache.exists() or context_cache.exists() or output.exists():
        raise FileExistsError("one-shot B10 SELECTION cache/output already exists")
    freeze = _verify_freeze(expected_freeze_sha256)
    _verify_selection_inputs(freeze=freeze, root=root, train_cache=train_cache)
    derivation = derive_b10_daily(
        root=root,
        output=validation_cache,
        split="VALIDATION",
        verify_hashes=True,
        sealed_validation_authorized=True,
    )
    frozen_data = freeze["data"]
    if (
        int(derivation["source_start_ms"])
        != int(frozen_data["b10_validation_source_period_ms"][0])
        or int(derivation["source_end_ms_exclusive"])
        != int(frozen_data["b10_validation_source_period_ms"][1])
    ):
        raise RuntimeError("derived B10 VALIDATION period differs from freeze")
    context = build_validation_context(
        train_cache=train_cache,
        validation_cache=validation_cache,
        output=context_cache,
        validation_source_start_ms=int(
            frozen_data["b10_validation_source_period_ms"][0]
        ),
        validation_source_end_ms_exclusive=int(
            frozen_data["b10_validation_source_period_ms"][1]
        ),
        clean_selection_start_ms=int(
            frozen_data["b10_selection_economic_start_ms"]
        ),
    )
    if (
        int(context["overlap_warmup_days"])
        != int(frozen_data["b10_overlap_warmup_days"])
        or int(context["economic_days"])
        != int(frozen_data["b10_selection_economic_days"])
        or int(context["validation_days"])
        != int(frozen_data["b10_validation_source_days"])
    ):
        raise RuntimeError("B10 selection partition differs from freeze")
    start = int(context["economic_start_ms"])
    baseline, _ = evaluate(context_cache, evaluation_start_ms=start)
    adverse, _ = evaluate(
        context_cache, evaluation_start_ms=start, execution_config=ADVERSE_COSTS
    )
    observed: dict[str, float | int | None] = {
        **{
            key: baseline["metrics"][key]
            for key in (
                "net_pnl",
                "annualized_return_fraction",
                "max_drawdown_fraction",
                "daily_sharpe_zero_rate",
                "daily_profit_factor",
                "positive_chronological_halves",
                "positive_months_fraction",
                "leave_best_month_pnl",
                "leave_best_symbol_pnl",
                "max_single_symbol_share",
            )
        },
        "adverse_cost_net_pnl": adverse["metrics"]["net_pnl"],
        "capacity_breaches": baseline["capacity_breaches"],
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
    baseline.update(
        {
            "phase": "SELECTION",
            "dataset": f"{derivation['dataset_id']}:VALIDATION",
            "preselection_freeze_sha256": expected_freeze_sha256.lower(),
            "authorization_record_sha256": hashlib.sha256(
                authorization_record.encode("utf-8")
            ).hexdigest(),
            "data_derivation": derivation,
            "selection_context": context,
            "economic_selection_period_ms": [
                start,
                int(derivation["source_end_ms_exclusive"]),
            ],
            "adverse_cost_stress": {
                "net_pnl": adverse["metrics"]["net_pnl"],
                "max_drawdown_fraction": adverse["metrics"][
                    "max_drawdown_fraction"
                ],
                "capacity_breaches": adverse["capacity_breaches"],
            },
            "selection_checks": checks,
            "selection_passed": all(row["passed"] for row in checks.values()),
            "authorized_validation_files_opened": derivation["sealed_files_opened"],
            "test_confirmation": "SEALED_UNOPENED",
            "confirmation_opened": False,
            "independent_cross_agent_reproduction": "PENDING",
        }
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(baseline, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return baseline


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument(
        "--train-cache", type=Path, default=Path("data/derived/b10/train_daily.npz")
    )
    parser.add_argument(
        "--validation-cache",
        type=Path,
        default=Path("data/derived/b10/validation_daily.npz"),
    )
    parser.add_argument(
        "--context-cache",
        type=Path,
        default=Path("data/derived/b10/m03_selection_context.npz"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/results/m03_lineage_002_selection.json"),
    )
    parser.add_argument("--authorization-record", required=True)
    parser.add_argument("--expected-freeze-sha256", required=True)
    args = parser.parse_args()
    result = run_selection(
        root=args.root,
        train_cache=args.train_cache,
        validation_cache=args.validation_cache,
        context_cache=args.context_cache,
        output=args.output,
        authorization_record=args.authorization_record,
        expected_freeze_sha256=args.expected_freeze_sha256,
    )
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
