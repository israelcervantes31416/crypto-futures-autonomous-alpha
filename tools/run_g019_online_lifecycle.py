"""Run the frozen G019 portfolio-level DEVELOPMENT campaign."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from greenfield.online_lifecycle_portfolio import Config, load_panel, run_campaign  # noqa: E402


def clean(value):
    if isinstance(value, np.ndarray):
        return [clean(item) for item in value.tolist()]
    if isinstance(value, (np.floating, np.integer, np.bool_)):
        return value.item()
    if isinstance(value, dict):
        return {key: clean(item) for key, item in value.items() if key != "daily_return"}
    if isinstance(value, (list, tuple)):
        return [clean(item) for item in value]
    return value


def main() -> int:
    panel = load_panel(ROOT / "data" / "derived" / "universe" / "usdm_daily_full_universe.npz")
    result = run_campaign(panel, Config())
    decisions = result.pop("decisions")
    equal_decisions = result.pop("equal_decisions")
    best_decisions = result.pop("best_decisions")
    stress_decisions = result.pop("stress_decisions")
    result["provenance"] = {
        "contract": "artifacts/freezes/g019_online_lifecycle_portfolio_contract.json",
        "data_sha256": "5e460b42b66abf2d53b8f0d673b7d4683450b89c4d697dfe673600ab7204cf30",
        "evidence_class": "DEVELOPMENT_TRAIN_ONLY_PSEUDO_OUT_OF_SAMPLE",
    }
    output = ROOT / "artifacts" / "results"
    result_path = output / "g019_online_lifecycle_portfolio.json"
    decisions_path = output / "g019_online_lifecycle_decisions.jsonl"
    result_path.write_text(json.dumps(clean(result), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    decisions_path.write_text("".join(json.dumps(clean(item), sort_keys=True) + "\n" for item in decisions), encoding="utf-8")
    summary = {key: clean(result[key]) for key in
               ("lifecycle_substrate", "candidate", "equal_weight_control", "best_single_control", "cost_stress", "gates")}
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

