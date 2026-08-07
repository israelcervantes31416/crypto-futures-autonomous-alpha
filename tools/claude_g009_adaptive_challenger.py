"""Run frozen G009 adaptive champion--challenger screen."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from greenfield.adaptive_challenger import Config, economic_metrics, load_panel, walk_forward  # noqa: E402
from tools import claude_l035_leg_concentration as l035  # noqa: E402

DATA = ROOT / "data" / "derived" / "b24" / "train_daily.npz"
OUT = ROOT / "artifacts" / "results" / "g009_adaptive_challenger.json"
CONTRACT = ROOT / "artifacts" / "freezes" / "g009_adaptive_challenger_contract.json"


def champion_on_scored_days(raw_panel: dict, scored: np.ndarray) -> dict:
    # The champion owns a normalized replay schema (funding_before/after, cache hash,
    # execution slices). Never manufacture that schema from the raw NPZ here.
    champion_panel = l035.rep.load_panel()
    result = l035.run(champion_panel, gross=0.5, legs=8)
    pnl = np.asarray(result["_daily_pnl"], float) / float(result["capital"])
    days = np.asarray(result["_days"])
    wanted_days = np.asarray(raw_panel["day_ms"])[np.isfinite(scored)]
    keep = np.isin(days, wanted_days)
    selected = pnl[keep]
    # L035's engine already carries its complete cost/funding accounting.
    zeros = np.zeros_like(selected)
    return economic_metrics(selected, selected, zeros, np.zeros(len(raw_panel["symbols"])))


def gates(model: dict, champion: dict) -> dict:
    screen_checks = {
        "net_positive": model["net_annual_pct"] > 0,
        "both_halves_positive": model["first_half_annual_pct"] > 0 and model["second_half_annual_pct"] > 0,
        "sharpe_at_least_075": (model["sharpe"] or -99) >= 0.75,
        "gross_exceeds_cost": model["gross_annual_pct"] > model["transaction_cost_annual_pct"],
        "max_dd_at_most_15pct": model["max_dd_pct"] <= 15,
        "top_symbol_at_most_25pct": model["top_symbol_share"] <= 0.25,
    }
    superior_checks = {
        "return_plus_2pp": model["net_annual_pct"] >= champion["net_annual_pct"] + 2,
        "sharpe_plus_015": (model["sharpe"] or -99) >= (champion["sharpe"] or 99) + 0.15,
        "drawdown_no_worse": model["max_dd_pct"] <= champion["max_dd_pct"],
        "es95_no_worse": model["es95_daily_pct"] >= champion["es95_daily_pct"],
        "all_windows_positive": model["all_windows_positive"],
        "zero_bootstrap_ruin": model["bootstrap_ruin_probability"] == 0,
    }
    return {"screen_checks": screen_checks, "screen_pass": all(screen_checks.values()),
            "superiority_checks": superior_checks, "superiority_pass": all(superior_checks.values())}


def main() -> int:
    if not CONTRACT.exists():
        raise RuntimeError("frozen contract missing")
    panel = load_panel(DATA)
    config = Config()
    data = __import__("greenfield.adaptive_challenger", fromlist=["causal_features"]).causal_features(panel)
    results = walk_forward(data, config)
    scored = results["RIDGE"].pop("_net")
    champion = champion_on_scored_days(panel, scored)
    for name, result in results.items():
        if "_net" in result:
            result.pop("_net")
        result["gates"] = gates(result, champion)
    survivors = [name for name, result in results.items() if result["gates"]["screen_pass"]]
    challengers = [name for name, result in results.items() if result["gates"]["superiority_pass"]]
    payload = {
        "id": "G009-ADAPTIVE-CHALLENGER", "mission": "MISSION-12",
        "contract": str(CONTRACT.relative_to(ROOT)).replace("\\", "/"),
        "evidence_class": "TRAIN_ONLY_PSEUDO_OUT_OF_SAMPLE_SCREENING_CANNOT_PROMOTE",
        "shared_harness": {"features": 20, "walk_forward": vars(config),
                           "models": list(results), "sealed_windows_read": False},
        "champion_identical_window": champion, "models": results,
        "screen_survivors": survivors, "superior_challengers": challengers,
        "verdict": "CHALLENGER_FOUND" if challengers else ("SCREEN_SURVIVOR" if survivors else "NO_SURVIVOR"),
    }
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8")
    print(json.dumps({"champion": champion, "models": {k: {x: v[x] for x in
          ("net_annual_pct", "geometric_annual_pct", "sharpe", "max_dd_pct", "es95_daily_pct")}
          for k, v in results.items()}, "survivors": survivors, "challengers": challengers,
          "verdict": payload["verdict"]}, indent=2, allow_nan=False))
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
