"""Run frozen G009 adaptive champion--challenger screen."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from greenfield.adaptive_challenger import (  # noqa: E402
    Config, block_ruin_probability, causal_features, economic_metrics, load_panel,
    meta_schedules, walk_forward,
)
from tools import claude_l035_leg_concentration as l035  # noqa: E402

DATA = ROOT / "data" / "derived" / "b24" / "train_daily.npz"
OUT = ROOT / "artifacts" / "results" / "g009_adaptive_challenger.json"
CONTRACT = ROOT / "artifacts" / "freezes" / "g009_adaptive_challenger_contract.json"
OVERLAY_CONTRACT = ROOT / "artifacts" / "freezes" / "g010_adaptive_champion_overlay_contract.json"
OVERLAY_OUT = ROOT / "artifacts" / "results" / "g010_adaptive_champion_overlay.json"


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
        "zero_capacity_breaches": model.get("capacity_breaches", 0) == 0,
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


def absolute_main() -> int:
    if not CONTRACT.exists():
        raise RuntimeError("frozen contract missing")
    panel = load_panel(DATA)
    config = Config()
    data = causal_features(panel)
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


def exact_replay(panel: dict, schedule: np.ndarray) -> dict:
    g0, l0 = l035.rep.GROSS_FRACTION_RISK_ON, l035.rep.LEGS_PER_SIDE
    l035.rep.GROSS_FRACTION_RISK_ON = 0.5
    l035.rep.LEGS_PER_SIDE = 8
    l035.rep.MINIMUM_ELIGIBLE_SYMBOLS = 16
    try:
        return l035.rep.run(panel, l035.rep.Scenario("BASELINE_100K"), lookback_days=14,
                            hold_days=5, causal_volume=True, gross_schedule=schedule)
    finally:
        l035.rep.GROSS_FRACTION_RISK_ON, l035.rep.LEGS_PER_SIDE = g0, l0
        l035.rep.MINIMUM_ELIGIBLE_SYMBOLS = 2 * l0


def replay_metrics(result: dict, raw_days: np.ndarray, start: int, windows: list[dict], seed: int) -> dict:
    days = np.asarray(result["_days"])
    pnl = np.asarray(result["_daily_pnl"], float) / float(result["capital"])
    keep = np.isin(days, raw_days[start:])
    selected = pnl[keep]
    sym = np.sum(np.asarray(result["_symbol_daily_pnl"], float)[keep], axis=0)
    metrics = economic_metrics(selected, selected, np.zeros_like(selected), sym)
    metrics["bootstrap_ruin_probability"] = block_ruin_probability(selected, seed)
    mapped = {int(day): value for day, value in zip(days, pnl)}
    per_window = []
    for w in windows:
        values = np.array([mapped.get(int(day), 0.0) for day in raw_days[w["start"]:w["stop"]]])
        per_window.append({"start_day_ms": w["start_day_ms"], "end_day_ms": w["end_day_ms"],
                           "net_annual_pct": float(np.mean(values) * 365 * 100)})
    metrics["windows"] = per_window
    metrics["all_windows_positive"] = bool(per_window and all(w["net_annual_pct"] > 0 for w in per_window))
    metrics["capacity_breaches"] = int(result["capacity_breaches"])
    return metrics


def overlay_main() -> int:
    if not OVERLAY_CONTRACT.exists():
        raise RuntimeError("G010 frozen contract missing")
    raw = load_panel(DATA)
    canonical = l035.rep.load_panel()
    config = Config()
    base = l035.run(canonical, gross=0.5, legs=8)
    base_by_day = {int(day): value / float(base["capital"])
                   for day, value in zip(base["_days"], base["_daily_pnl"])}
    base_daily = np.array([base_by_day.get(int(day), 0.0) for day in raw["day_ms"]])
    data = causal_features(raw)
    schedules, windows = meta_schedules(data, base_daily, config)
    start = windows[0]["start"] if windows else len(raw["day_ms"])
    comparator_schedule = np.zeros(len(raw["day_ms"]))
    comparator_schedule[start:] = 1.0
    champion = replay_metrics(exact_replay(canonical, comparator_schedule), raw["day_ms"],
                              start, windows, config.seed)
    models = {}
    for name, schedule in schedules.items():
        result = replay_metrics(exact_replay(canonical, schedule), raw["day_ms"],
                                start, windows, config.seed)
        result["action_distribution"] = {str(x): int(np.sum(schedule == x)) for x in (0.0, 0.5, 1.0, 1.5)}
        result["gates"] = gates(result, champion)
        models[name] = result
    survivors = [k for k, v in models.items() if v["gates"]["screen_pass"]]
    challengers = [k for k, v in models.items() if v["gates"]["superiority_pass"]]
    payload = {
        "id": "G010-ADAPTIVE-CHAMPION-OVERLAY", "mission": "MISSION-12",
        "contract": str(OVERLAY_CONTRACT.relative_to(ROOT)).replace("\\", "/"),
        "evidence_class": "TRAIN_ONLY_PSEUDO_OUT_OF_SAMPLE_SCREENING_CANNOT_PROMOTE",
        "champion_identical_window": champion, "models": models,
        "screen_survivors": survivors, "superior_challengers": challengers,
        "verdict": "CHALLENGER_FOUND" if challengers else ("SCREEN_SURVIVOR" if survivors else "NO_SURVIVOR"),
    }
    OVERLAY_OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8")
    print(json.dumps({"champion": champion, "models": {k: {x: v[x] for x in
          ("net_annual_pct", "geometric_annual_pct", "sharpe", "max_dd_pct", "es95_daily_pct")}
          for k, v in models.items()}, "survivors": survivors, "challengers": challengers,
          "verdict": payload["verdict"]}, indent=2, allow_nan=False))
    print(f"wrote {OVERLAY_OUT.relative_to(ROOT)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("g009", "g010"), default="g009")
    args = parser.parse_args()
    return overlay_main() if args.mode == "g010" else absolute_main()


if __name__ == "__main__":
    raise SystemExit(main())
