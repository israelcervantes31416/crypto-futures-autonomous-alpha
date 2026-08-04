"""Build the deterministic Lineage-007 2025 SELECTION freeze."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


CODE_ALLOWLIST = (
    "alpha_engine/lineage_005_carry_replay.py",
    "alpha_engine/lineage_006_binance_operability.py",
    "alpha_engine/lineage_006_binance_replay.py",
    "alpha_engine/lineage_006_capacity.py",
    "alpha_engine/lineage_006_inverse_carry.py",
    "alpha_engine/lineage_007_funding_hysteresis.py",
    "alpha_engine/lineage_007_selection_contract.py",
    "alpha_engine/portfolio.py",
)
SPEC_ALLOWLIST = (
    "docs/research/M03_LINEAGE_006_BINANCE_OPERABILITY_SPEC.md",
    "docs/research/M03_LINEAGE_007_CAUSAL_FUNDING_HYSTERESIS_SPEC.md",
    "docs/research/M03_LINEAGE_007_ROBUSTNESS_SPEC.md",
    "docs/research/M03_LINEAGE_007_SELECTION_FREEZE_SPEC.md",
)
TEST_ALLOWLIST = (
    "tests/test_lineage_006_binance_operability.py",
    "tests/test_lineage_006_binance_replay.py",
    "tests/test_lineage_007_funding_hysteresis.py",
    "tests/test_lineage_007_selection_contract.py",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _canonical_sha256(value: dict[str, object]) -> str:
    encoded = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _files(root: Path, paths: tuple[str, ...]) -> list[dict[str, object]]:
    rows = []
    for relative in paths:
        path = root / relative
        if not path.is_file():
            raise FileNotFoundError(f"freeze allowlist file missing: {relative}")
        rows.append(
            {
                "path": relative,
                "sha256": _sha256(path),
                "bytes": path.stat().st_size,
            }
        )
    return rows


def build(root: Path) -> dict[str, object]:
    freeze: dict[str, object] = {
        "schema_version": "1.0",
        "freeze_id": "M03-LINEAGE-007-SELECTION-2025",
        "candidate_id": "M03-LINEAGE-007-CAUSAL-FUNDING-HYSTERESIS",
        "phase": "AWAITING_SELECTION_AUTHORIZATION",
        "candidate_unique": True,
        "parameters_optimized": False,
        "candidate": {
            "symbols": ["BTCUSD_PERP", "ETHUSD_PERP", "XRPUSD_PERP"],
            "reference_capital_usd": 100000.0,
            "equal_fixed_sleeves": True,
            "lookback_complete_days": 28,
            "entry_trailing_funding": 0.0072,
            "exit_trailing_funding": 0.0036,
            "capital_redistributed_when_flat": False,
            "baseline_transition_bps_per_side": 18.0,
            "adverse_transition_bps_per_side": 25.0,
            "baseline_funding_sweep_bps": 25.0,
            "adverse_funding_sweep_bps": 50.0,
        },
        "authoritative_results": {
            "development": {
                "path": "artifacts/results/m03_lineage_007_funding_hysteresis.json",
                "sha256": "7310617854ffd01e2ca91ae7ab6d417544ac7d317a5eb9f90f4e670dba86bcaf",
            },
            "robustness": {
                "path": "artifacts/results/m03_lineage_007_robustness.json",
                "sha256": "7794ad281534de15a2b1e58c0fc60ff80093a66d3e86cc96817570f7034efba1",
            },
            "target_operability": {
                "path": "artifacts/results/m03_lineage_006_binance_operability.json",
                "sha256": "d012b442a960a7dba724f9c14f16ae11752518eeb8afba86f9b8bcc836d5d1f2",
            },
        },
        "development_data": {
            "binance_static_manifest_sha256": "e1c278a559dfbe9769af988dcec20ebaebbcbfd90927ad35439ddb315760345f",
            "binance_public_funding_manifest_sha256": "d598009aa0a060865be7d0b9a31b01a9e1888ab87051dc9ae0cdf25a75b83a6b",
        },
        "code_allowlist": _files(root, CODE_ALLOWLIST),
        "spec_allowlist": _files(root, SPEC_ALLOWLIST),
        "test_allowlist": _files(root, TEST_ALLOWLIST),
        "selection_data_contract": {
            "status": "SEALED_UNACQUIRED",
            "score_period_ms": [1735689600000, 1767225600000],
            "warmup_period_ms": [1733270400000, 1735689600000],
            "score_start_state": "FLAT",
            "non_scored_boundary_open_ms": 1767225600000,
            "sources": [
                "BINANCE_OFFICIAL_CHECKSUMMED_STATIC_SPOT_1D_KLINES",
                "BINANCE_OFFICIAL_CHECKSUMMED_STATIC_COIN_M_1D_KLINES",
                "BINANCE_PUBLIC_GET_DAPI_V1_FUNDING_RATE",
            ],
            "imputation_allowed": False,
            "open_once": True,
        },
        "selection_floors": {
            "baseline_net_pnl_positive": True,
            "adverse_net_pnl_positive": True,
            "positive_chronological_halves": 2,
            "minimum_positive_quarters": 3,
            "maximum_drawdown_fraction": 0.05,
            "leave_best_symbol_pnl_positive": True,
            "leave_best_month_pnl_positive": True,
            "maximum_single_symbol_share": 0.60,
            "funding_inverted_net_pnl_negative": True,
            "funding_zero_basis_only_net_pnl_negative": True,
            "minimum_active_days_per_symbol": 90,
            "minimum_total_active_symbol_days": 270,
            "capacity_margin_liquidation_all_pass": True,
        },
        "post_selection": {
            "pass": "AWAITING_CONFIRMATION_AUTHORIZATION",
            "fail": "CONSUME_2025_CLOSE_CANDIDATE_CONTINUE_DEVELOPMENT",
            "retuning_against_2025_allowed": False,
        },
        "prohibited": [
            "TEST",
            "CONFIRMATION",
            "CREDENTIALS",
            "ACCOUNT_ENDPOINTS",
            "ORDER_ENDPOINTS",
            "BINANCE_DEMO",
            "CAPITAL",
            "SHADOW",
            "PERSISTENT_PROCESS",
        ],
        "independent_cross_agent_reproduction": "PENDING",
    }
    freeze["freeze_sha256"] = _canonical_sha256(freeze)
    return freeze


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    freeze = build(args.root.resolve())
    if args.output.exists():
        raise FileExistsError(f"selection freeze exists: {args.output}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(freeze, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(freeze, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
