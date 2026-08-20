"""Run frozen G017 without touching B33 SELECTION."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import sklearn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from greenfield.oi_participation_trend import Config, load_b33_daily, run_campaign  # noqa: E402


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
    development = ROOT / "data" / "derived" / "b33" / "development"
    result = run_campaign(load_b33_daily(development), Config())
    base_trades = result.pop("base_trades")
    sensor_trades = result.pop("sensor_trades")
    stress_trades = result.pop("stress_trades")
    result["provenance"] = {
        "contract": "artifacts/freezes/g017_oi_participation_trend_contract.json",
        "source": "B33 DEVELOPMENT 2021-12-01..2023-12-31 only",
        "selection_opened": False,
        "evidence_class": "DEVELOPMENT_TRAIN_ONLY_PSEUDO_OUT_OF_SAMPLE",
        "scikit_learn": sklearn.__version__,
    }
    output = ROOT / "artifacts" / "results"
    result_path = output / "g017_oi_participation_trend.json"
    paths = {
        output / "g017_base_trades.jsonl": base_trades,
        output / "g017_sensor_trades.jsonl": sensor_trades,
        output / "g017_sensor_stress_trades.jsonl": stress_trades,
    }
    result_path.write_text(json.dumps(clean(result), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for path, rows in paths.items():
        path.write_text("".join(json.dumps(clean(row), sort_keys=True) + "\n" for row in rows), encoding="utf-8")
    summary = {key: clean(result[key]) for key in
               ("base", "sensors", "paired_bootstrap", "reliability", "gates")}
    summary["base"].pop("walk_forward_windows", None)
    summary["sensors"].pop("walk_forward_windows", None)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

