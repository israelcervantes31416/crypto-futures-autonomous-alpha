"""Run frozen G020 DEVELOPMENT directional-regime campaign."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from greenfield.directional_regime_beta import Config, load_panel, run_campaign  # noqa: E402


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
    schedule = result.pop("schedule")
    result["provenance"] = {"contract": "artifacts/freezes/g020_directional_regime_beta_contract.json",
                            "data_sha256": "5e460b42b66abf2d53b8f0d673b7d4683450b89c4d697dfe673600ab7204cf30",
                            "evidence_class": "DEVELOPMENT_TRAIN_ONLY_PSEUDO_OUT_OF_SAMPLE"}
    output = ROOT / "artifacts" / "results"
    result_path = output / "g020_directional_regime_beta.json"
    schedule_path = output / "g020_directional_regime_schedule.jsonl"
    result_path.write_text(json.dumps(clean(result), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    rows = ({"day_ms": int(panel["day_ms"][day]), "action": int(action)}
            for day, action in enumerate(schedule) if np.isfinite(action))
    schedule_path.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8")
    summary = {key: clean(result[key]) for key in ("candidate", "controls", "cost_stress", "gates")}
    summary["candidate"].pop("walk_forward_windows", None)
    for item in summary["controls"].values():
        item.pop("walk_forward_windows", None)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

