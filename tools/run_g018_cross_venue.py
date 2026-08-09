"""Run frozen G018 on Coinbase/Binance DEVELOPMENT only."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import sklearn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import coinbase_spot_candles_path  # noqa: E402
from greenfield.cross_venue_spot_leadership import Config, load_b33_daily, run_campaign  # noqa: E402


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
    panel = load_b33_daily(ROOT / "data" / "derived" / "b33" / "development")
    result = run_campaign(panel, coinbase_spot_candles_path("1d"), Config())
    base_trades, cross_trades = result.pop("base_trades"), result.pop("cross_trades")
    stress_trades = result.pop("stress_trades")
    result["provenance"] = {
        "contract": "artifacts/freezes/g018_cross_venue_spot_leadership_contract.json",
        "coinbase_manifest": "artifacts/results/g018_coinbase_acquisition_manifest.json",
        "b33_selection_opened": False, "scikit_learn": sklearn.__version__,
        "evidence_class": "DEVELOPMENT_TRAIN_ONLY_PSEUDO_OUT_OF_SAMPLE",
    }
    output = ROOT / "artifacts" / "results"
    result_path = output / "g018_cross_venue_spot_leadership.json"
    rows = {
        output / "g018_base_trades.jsonl": base_trades,
        output / "g018_cross_venue_trades.jsonl": cross_trades,
        output / "g018_cross_venue_stress_trades.jsonl": stress_trades,
    }
    result_path.write_text(json.dumps(clean(result), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for path, trades in rows.items():
        path.write_text("".join(json.dumps(clean(trade), sort_keys=True) + "\n" for trade in trades), encoding="utf-8")
    summary = {key: clean(result[key]) for key in
               ("coverage", "base", "cross_venue", "paired_bootstrap", "reliability", "gates")}
    summary["base"].pop("walk_forward_windows", None)
    summary["cross_venue"].pop("walk_forward_windows", None)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
