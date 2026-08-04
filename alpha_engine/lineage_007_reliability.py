"""Deterministic reliability stress for the frozen Lineage-007 candidate."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections.abc import Mapping
from pathlib import Path

import numpy as np

from alpha_engine.lineage_007_freeze import build as build_freeze


CANDIDATE_RESULT_SHA256 = (
    "7310617854ffd01e2ca91ae7ab6d417544ac7d317a5eb9f90f4e670dba86bcaf"
)
LEDGER_SHA256 = "1aa4e13700abb8f541c86c4d9c30986329168bf0bd980c77d13e706b43d327df"
FREEZE_SHA256 = "5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433"
EXPECTED_SYMBOLS = ("BTCUSD_PERP", "ETHUSD_PERP", "XRPUSD_PERP")
REFERENCE_CAPITAL = 100_000.0
POST_2021_START_MS = 1_640_995_200_000
TOP_DAYS_REMOVED = 5
FUNDING_RECEIPT_FRACTION = 0.50
OUTAGE_DAYS = 14
ROLLING_DAYS = 365
ROLLING_PNL_FLOOR = -2_000.0
ROLLING_POSITIVE_FRACTION_FLOOR = 0.75
BOOTSTRAP_SEED = 20_260_801
BOOTSTRAP_DRAWS = 20_000
BOOTSTRAP_BLOCK_DAYS = 28
BOOTSTRAP_POSITIVE_PROBABILITY_FLOOR = 0.80
BOOTSTRAP_Q05_FLOOR = -2_000.0

LEDGER_FIELDS = (
    "day_ms",
    "symbol",
    "active",
    "coin_and_inverse_mark_pnl",
    "funding_pnl",
    "funding_sweep_cost_pnl",
    "transition_cost_pnl",
    "net_pnl",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_ledger(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as source:
        missing = sorted(set(LEDGER_FIELDS).difference(source.files))
        if missing:
            raise ValueError(f"Lineage-007 reliability ledger missing fields: {missing}")
        return {field: np.asarray(source[field]) for field in LEDGER_FIELDS}


def _aggregate_ledger(ledger: Mapping[str, np.ndarray]) -> dict[str, np.ndarray]:
    missing = sorted(set(LEDGER_FIELDS).difference(ledger))
    if missing:
        raise ValueError(f"Lineage-007 reliability ledger missing fields: {missing}")

    arrays = {field: np.asarray(ledger[field]) for field in LEDGER_FIELDS}
    rows = int(arrays["day_ms"].size)
    if rows == 0 or any(array.ndim != 1 or array.size != rows for array in arrays.values()):
        raise ValueError("Lineage-007 reliability ledger arrays must be non-empty 1D peers")
    if np.any(np.diff(arrays["day_ms"].astype(np.int64)) < 0):
        raise ValueError("Lineage-007 reliability ledger days are not ordered")

    symbols = tuple(sorted(str(value) for value in np.unique(arrays["symbol"])))
    if symbols != EXPECTED_SYMBOLS:
        raise ValueError(f"unexpected Lineage-007 symbols: {symbols}")

    days, inverse, counts = np.unique(
        arrays["day_ms"].astype(np.int64), return_inverse=True, return_counts=True
    )
    if np.any(counts != len(EXPECTED_SYMBOLS)):
        raise ValueError("each Lineage-007 day must contain exactly three symbol rows")
    for day_index in range(days.size):
        observed = tuple(sorted(str(value) for value in arrays["symbol"][inverse == day_index]))
        if observed != EXPECTED_SYMBOLS:
            raise ValueError(f"Lineage-007 day {int(days[day_index])} has invalid symbols")

    numeric_fields = (
        "coin_and_inverse_mark_pnl",
        "funding_pnl",
        "funding_sweep_cost_pnl",
        "transition_cost_pnl",
        "net_pnl",
    )
    for field in numeric_fields:
        values = arrays[field].astype(np.float64)
        if not np.all(np.isfinite(values)):
            raise ValueError(f"Lineage-007 ledger has non-finite {field}")
        arrays[field] = values

    row_recomputed = (
        arrays["coin_and_inverse_mark_pnl"]
        + arrays["funding_pnl"]
        + arrays["funding_sweep_cost_pnl"]
        + arrays["transition_cost_pnl"]
    )
    if not np.allclose(row_recomputed, arrays["net_pnl"], rtol=0.0, atol=1e-8):
        raise AssertionError("Lineage-007 reliability ledger does not reconcile by row")

    aggregated: dict[str, np.ndarray] = {"day_ms": days}
    for field in numeric_fields:
        aggregated[field] = np.bincount(
            inverse, weights=arrays[field], minlength=days.size
        ).astype(np.float64)
    aggregated["positive_funding_receipts"] = np.bincount(
        inverse,
        weights=np.maximum(arrays["funding_pnl"], 0.0),
        minlength=days.size,
    ).astype(np.float64)
    aggregated["negative_funding_liabilities"] = np.bincount(
        inverse,
        weights=np.minimum(arrays["funding_pnl"], 0.0),
        minlength=days.size,
    ).astype(np.float64)
    return aggregated


def _circular_block_bootstrap(
    daily_pnl: np.ndarray,
    *,
    draws: int,
    seed: int,
    horizon_days: int,
    block_days: int,
) -> np.ndarray:
    if draws <= 0 or horizon_days <= 0 or block_days <= 0:
        raise ValueError("bootstrap dimensions must be positive")
    if daily_pnl.size < horizon_days:
        raise ValueError("bootstrap requires at least one full horizon")
    rng = np.random.default_rng(seed)
    totals = np.zeros(draws, dtype=np.float64)
    remaining = horizon_days
    while remaining:
        take = min(block_days, remaining)
        starts = rng.integers(0, daily_pnl.size, size=draws)
        for offset in range(take):
            totals += daily_pnl[(starts + offset) % daily_pnl.size]
        remaining -= take
    return totals


def evaluate_ledger(
    ledger: Mapping[str, np.ndarray],
    *,
    bootstrap_draws: int = BOOTSTRAP_DRAWS,
    bootstrap_seed: int = BOOTSTRAP_SEED,
) -> dict[str, object]:
    daily = _aggregate_ledger(ledger)
    days = daily["day_ms"]
    net = daily["net_pnl"]
    total = float(np.sum(net))

    post_2021 = float(np.sum(net[days >= POST_2021_START_MS]))
    best_days = np.sort(net)[-TOP_DAYS_REMOVED:]
    leave_best_days = float(total - np.sum(best_days))

    funding_haircut_net = float(
        np.sum(
            daily["coin_and_inverse_mark_pnl"]
            + FUNDING_RECEIPT_FRACTION * daily["positive_funding_receipts"]
            + daily["negative_funding_liabilities"]
            + daily["funding_sweep_cost_pnl"]
            + daily["transition_cost_pnl"]
        )
    )

    outage_receipts = np.convolve(
        daily["positive_funding_receipts"], np.ones(OUTAGE_DAYS), mode="valid"
    )
    outage_start = int(np.argmax(outage_receipts))
    outage_net = float(total - outage_receipts[outage_start])

    rolling = np.convolve(net, np.ones(ROLLING_DAYS), mode="valid")
    rolling_worst = int(np.argmin(rolling))
    rolling_minimum = float(rolling[rolling_worst])
    rolling_positive_fraction = float(np.mean(rolling > 0.0))

    bootstrap = _circular_block_bootstrap(
        net,
        draws=bootstrap_draws,
        seed=bootstrap_seed,
        horizon_days=ROLLING_DAYS,
        block_days=BOOTSTRAP_BLOCK_DAYS,
    )
    bootstrap_probability_positive = float(np.mean(bootstrap > 0.0))
    bootstrap_quantiles = {
        "q05": float(np.quantile(bootstrap, 0.05)),
        "q50": float(np.quantile(bootstrap, 0.50)),
        "q95": float(np.quantile(bootstrap, 0.95)),
    }

    checks = {
        "post_2021_net_pnl_positive": {
            "value": post_2021,
            "floor": 0.0,
            "passed": post_2021 > 0.0,
        },
        "leave_best_five_days_net_pnl_positive": {
            "value": leave_best_days,
            "floor": 0.0,
            "passed": leave_best_days > 0.0,
        },
        "half_positive_funding_receipts_net_pnl_positive": {
            "value": funding_haircut_net,
            "floor": 0.0,
            "passed": funding_haircut_net > 0.0,
        },
        "worst_fourteen_day_receipt_outage_net_pnl_positive": {
            "value": outage_net,
            "floor": 0.0,
            "passed": outage_net > 0.0,
        },
        "minimum_rolling_365d_net_pnl": {
            "value": rolling_minimum,
            "floor": ROLLING_PNL_FLOOR,
            "passed": rolling_minimum > ROLLING_PNL_FLOOR,
        },
        "positive_rolling_365d_fraction": {
            "value": rolling_positive_fraction,
            "floor": ROLLING_POSITIVE_FRACTION_FLOOR,
            "passed": rolling_positive_fraction >= ROLLING_POSITIVE_FRACTION_FLOOR,
        },
        "bootstrap_probability_positive_365d": {
            "value": bootstrap_probability_positive,
            "floor": BOOTSTRAP_POSITIVE_PROBABILITY_FLOOR,
            "passed": bootstrap_probability_positive
            >= BOOTSTRAP_POSITIVE_PROBABILITY_FLOOR,
        },
        "bootstrap_q05_365d_net_pnl": {
            "value": bootstrap_quantiles["q05"],
            "floor": BOOTSTRAP_Q05_FLOOR,
            "passed": bootstrap_quantiles["q05"] > BOOTSTRAP_Q05_FLOOR,
        },
    }
    passed = all(bool(row["passed"]) for row in checks.values())
    return {
        "passed": passed,
        "checks": checks,
        "diagnostics": {
            "baseline_net_pnl": total,
            "post_2021_net_pnl": post_2021,
            "best_five_days_pnl": [float(value) for value in best_days[::-1]],
            "leave_best_five_days_net_pnl": leave_best_days,
            "half_positive_funding_receipts_net_pnl": funding_haircut_net,
            "worst_fourteen_day_receipt_outage": {
                "removed_positive_funding_receipts": float(
                    outage_receipts[outage_start]
                ),
                "stressed_net_pnl": outage_net,
                "start_day_ms": int(days[outage_start]),
                "end_day_ms": int(days[outage_start + OUTAGE_DAYS - 1]),
            },
            "rolling_365d": {
                "minimum_net_pnl": rolling_minimum,
                "positive_fraction": rolling_positive_fraction,
                "worst_start_day_ms": int(days[rolling_worst]),
                "worst_end_day_ms": int(days[rolling_worst + ROLLING_DAYS - 1]),
                "windows": int(rolling.size),
            },
            "circular_block_bootstrap": {
                "draws": int(bootstrap_draws),
                "seed": int(bootstrap_seed),
                "horizon_days": ROLLING_DAYS,
                "block_days": BOOTSTRAP_BLOCK_DAYS,
                "probability_positive": bootstrap_probability_positive,
                "quantiles": bootstrap_quantiles,
            },
        },
    }


def run(
    root: Path,
    candidate_result_path: Path,
    freeze_path: Path,
    ledger_path: Path,
    output_path: Path,
) -> dict[str, object]:
    root = root.resolve()
    candidate_result_path = candidate_result_path.resolve()
    freeze_path = freeze_path.resolve()
    ledger_path = ledger_path.resolve()
    output_path = output_path.resolve()

    candidate_sha = _sha256(candidate_result_path)
    if candidate_sha != CANDIDATE_RESULT_SHA256:
        raise ValueError(f"candidate result hash mismatch: {candidate_sha}")
    candidate = json.loads(candidate_result_path.read_text(encoding="utf-8"))
    if candidate.get("sealed_files_opened"):
        raise PermissionError("candidate result reports sealed files opened")
    if candidate.get("ledger", {}).get("sha256") != LEDGER_SHA256:
        raise ValueError("candidate result ledger hash is not authoritative")

    ledger_sha = _sha256(ledger_path)
    if ledger_sha != LEDGER_SHA256:
        raise ValueError(f"ledger hash mismatch: {ledger_sha}")

    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    if freeze.get("freeze_sha256") != FREEZE_SHA256:
        raise ValueError("stored freeze canonical hash mismatch")
    if freeze != build_freeze(root):
        raise ValueError("stored freeze no longer rebuilds deterministically")
    if freeze["phase"] != "AWAITING_SELECTION_AUTHORIZATION":
        raise ValueError("freeze phase is not awaiting selection authorization")
    if freeze["selection_data_contract"]["status"] != "SEALED_UNACQUIRED":
        raise PermissionError("Lineage-007 2025 data is not sealed and unacquired")

    evaluation = evaluate_ledger(_load_ledger(ledger_path))
    passed = bool(evaluation["passed"])
    result: dict[str, object] = {
        "schema_version": "1.0",
        "lineage_id": "M03-LINEAGE-007-CAUSAL-FUNDING-HYSTERESIS",
        "diagnostic_id": "M03-LINEAGE-007-RELIABILITY-STRESS",
        "phase": "DEVELOPMENT_DIAGNOSTIC",
        "qualification_status": (
            "PASS_RETAIN_AWAITING_SELECTION_AUTHORIZATION"
            if passed
            else "NO_PASS_DO_NOT_REQUEST_SELECTION"
        ),
        "reliability_screen_passed": passed,
        "candidate_parameters_changed": False,
        "scenario_selection_allowed": False,
        "independent_cross_agent_reproduction": "PENDING",
        "sealed_files_opened": False,
        "credentials_used": False,
        "account_endpoints_used": False,
        "order_endpoints_used": False,
        "mainnet_execution_used": False,
        "persistent_process_used": False,
        "metadata": {
            "candidate_result": str(candidate_result_path),
            "candidate_result_sha256": candidate_sha,
            "ledger": str(ledger_path),
            "ledger_sha256": ledger_sha,
            "freeze": str(freeze_path),
            "freeze_sha256": FREEZE_SHA256,
            "development_period_ms": candidate["metadata"]["replay_period_ms"],
        },
        "contract": {
            "reference_capital": REFERENCE_CAPITAL,
            "top_days_removed": TOP_DAYS_REMOVED,
            "positive_funding_receipt_fraction": FUNDING_RECEIPT_FRACTION,
            "receipt_outage_days": OUTAGE_DAYS,
            "rolling_days": ROLLING_DAYS,
            "rolling_pnl_floor": ROLLING_PNL_FLOOR,
            "rolling_positive_fraction_floor": ROLLING_POSITIVE_FRACTION_FLOOR,
            "bootstrap_draws": BOOTSTRAP_DRAWS,
            "bootstrap_seed": BOOTSTRAP_SEED,
            "bootstrap_block_days": BOOTSTRAP_BLOCK_DAYS,
            "bootstrap_positive_probability_floor": (
                BOOTSTRAP_POSITIVE_PROBABILITY_FLOOR
            ),
            "bootstrap_q05_floor": BOOTSTRAP_Q05_FLOOR,
        },
        "evaluation": evaluation,
    }
    if output_path.exists():
        raise FileExistsError(f"Lineage-007 reliability result exists: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--candidate-result",
        type=Path,
        default=Path("artifacts/results/m03_lineage_007_funding_hysteresis.json"),
    )
    parser.add_argument(
        "--freeze",
        type=Path,
        default=Path("artifacts/freezes/m03_lineage_007_selection_2025_freeze.json"),
    )
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/results/m03_lineage_007_reliability_stress.json"),
    )
    args = parser.parse_args()
    print(
        json.dumps(
            run(
                args.root,
                args.candidate_result,
                args.freeze,
                args.ledger,
                args.output,
            ),
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
