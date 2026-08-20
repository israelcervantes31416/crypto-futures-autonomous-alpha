"""Run the frozen G015 DEVELOPMENT campaign and write auditable artifacts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import sklearn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from greenfield.first_passage_distributional import Config, load_panel, run_campaign  # noqa: E402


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
    panel_path = ROOT / "data" / "derived" / "universe" / "usdm_daily_full_universe.npz"
    result_path = ROOT / "artifacts" / "results" / "g015_first_passage_distributional.json"
    trades_path = ROOT / "artifacts" / "results" / "g015_first_passage_trades.jsonl"
    stress_path = ROOT / "artifacts" / "results" / "g015_first_passage_stress_trades.jsonl"
    result = run_campaign(load_panel(panel_path), Config())
    result["provenance"] = {
        "contract": "artifacts/freezes/g015_first_passage_distributional_contract.json",
        "data_sha256": "5e460b42b66abf2d53b8f0d673b7d4683450b89c4d697dfe673600ab7204cf30",
        "evidence_class": "DEVELOPMENT_TRAIN_ONLY_PSEUDO_OUT_OF_SAMPLE",
        "scikit_learn": sklearn.__version__,
    }
    trades, stress_trades = result.pop("trades"), result.pop("stress_trades")
    result_path.write_text(json.dumps(clean(result), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    trades_path.write_text("".join(json.dumps(clean(item), sort_keys=True) + "\n" for item in trades), encoding="utf-8")
    stress_path.write_text("".join(json.dumps(clean(item), sort_keys=True) + "\n" for item in stress_trades), encoding="utf-8")
    summary = {
        "substrate": result["substrate"],
        "candidate": {key: value for key, value in clean(result["candidate"]).items()
                      if key not in ("walk_forward_windows",)},
        "gates": result["gates"],
        "artifacts": [str(result_path), str(trades_path), str(stress_path)],
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
