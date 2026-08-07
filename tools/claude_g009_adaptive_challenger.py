"""Run frozen G009 adaptive champion--challenger screen."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import http.client
import io
import json
import sys
import threading
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from greenfield.adaptive_challenger import (  # noqa: E402
    Config, block_ruin_probability, causal_features, economic_metrics, load_panel,
    hidden_regime_schedule, meta_schedules, walk_forward,
)
from tools import claude_l035_leg_concentration as l035  # noqa: E402

DATA = ROOT / "data" / "derived" / "b24" / "train_daily.npz"
OUT = ROOT / "artifacts" / "results" / "g009_adaptive_challenger.json"
CONTRACT = ROOT / "artifacts" / "freezes" / "g009_adaptive_challenger_contract.json"
OVERLAY_CONTRACT = ROOT / "artifacts" / "freezes" / "g010_adaptive_champion_overlay_contract.json"
OVERLAY_OUT = ROOT / "artifacts" / "results" / "g010_adaptive_champion_overlay.json"
AUDIT_CONTRACT = ROOT / "artifacts" / "freezes" / "g010b_boosted_meta_audit_contract.json"
AUDIT_OUT = ROOT / "artifacts" / "results" / "g010b_boosted_meta_audit.json"
UTILITY_CONTRACT = ROOT / "artifacts" / "freezes" / "g011_utility_flat_gate_contract.json"
UTILITY_OUT = ROOT / "artifacts" / "results" / "g011_utility_flat_gate.json"
POSITIONING_CONTRACT = ROOT / "artifacts" / "freezes" / "g012_positioning_information_contract.json"
POSITIONING_DATA = ROOT / "data" / "derived" / "positioning" / "train_positioning_40.npz"
POSITIONING_SOURCE_MANIFEST = ROOT / "data" / "derived" / "positioning" / "source_manifest.jsonl"
POSITIONING_MANIFEST = ROOT / "artifacts" / "results" / "g012_positioning_acquisition_manifest.json"
REGIME_CONTRACT = ROOT / "artifacts" / "freezes" / "g013_hidden_regime_utility_contract.json"
REGIME_OUT = ROOT / "artifacts" / "results" / "g013_hidden_regime_utility.json"

POSITIONING_FIELDS = (
    "sum_open_interest", "sum_open_interest_value",
    "count_toptrader_long_short_ratio", "sum_toptrader_long_short_ratio",
    "count_long_short_ratio", "sum_taker_long_short_vol_ratio",
)
_HTTP_LOCAL = threading.local()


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


def aligned_returns(result: dict, raw_days: np.ndarray) -> np.ndarray:
    mapped = {int(day): value / float(result["capital"])
              for day, value in zip(result["_days"], result["_daily_pnl"])}
    return np.array([mapped.get(int(day), 0.0) for day in raw_days])


def paired_block_bootstrap(delta: np.ndarray, seed: int, paths: int = 2000,
                           block: int = 20) -> dict:
    rng = np.random.default_rng(seed)
    delta = np.asarray(delta, float)
    draws = np.empty(paths)
    for p in range(paths):
        sample = []
        while len(sample) < len(delta):
            start = int(rng.integers(0, max(1, len(delta) - block + 1)))
            sample.extend(delta[start:start + block])
        draws[p] = np.mean(sample[:len(delta)]) * 365 * 100
    return {"observed_delta_annual_pct": float(np.mean(delta) * 365 * 100),
            "ci95_low_pct": float(np.quantile(draws, 0.025)),
            "ci95_high_pct": float(np.quantile(draws, 0.975)),
            "probability_delta_positive": float(np.mean(draws > 0))}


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


def audit_main() -> int:
    if not AUDIT_CONTRACT.exists() or not OVERLAY_OUT.exists():
        raise RuntimeError("G010b contract or G010 result missing")
    raw = load_panel(DATA)
    canonical = l035.rep.load_panel()
    config = Config()
    base = l035.run(canonical, gross=0.5, legs=8)
    base_map = {int(day): value / float(base["capital"])
                for day, value in zip(base["_days"], base["_daily_pnl"])}
    base_daily = np.array([base_map.get(int(day), 0.0) for day in raw["day_ms"]])
    data = causal_features(raw)
    schedules, windows = meta_schedules(data, base_daily, config)
    start = windows[0]["start"]
    champion_schedule = np.zeros(len(raw["day_ms"])); champion_schedule[start:] = 1.0
    champion_replay = exact_replay(canonical, champion_schedule)
    boosted_replay = exact_replay(canonical, schedules["BOOSTED_META"])
    champion_daily = aligned_returns(champion_replay, raw["day_ms"])
    boosted_daily = aligned_returns(boosted_replay, raw["day_ms"])
    delta = boosted_daily[start:] - champion_daily[start:]
    bootstrap = paired_block_bootstrap(delta, config.seed)

    paired_windows = []
    for w in windows:
        c = champion_daily[w["start"]:w["stop"]]
        b = boosted_daily[w["start"]:w["stop"]]
        paired_windows.append({"start_day_ms": w["start_day_ms"],
                               "delta_annual_pct": float(np.mean(b - c) * 365 * 100)})
    positive_windows = sum(w["delta_annual_pct"] > 0 for w in paired_windows)
    half = len(delta) // 2
    half_deltas = [float(np.mean(delta[:half]) * 365 * 100),
                   float(np.mean(delta[half:]) * 365 * 100)]

    schedule = schedules["BOOSTED_META"]
    action_utility = {}
    for action in (0.5, 1.0, 1.5):
        values = boosted_daily[(schedule == action) & (np.arange(len(schedule)) >= start)]
        action_utility[str(action)] = {"observations": int(len(values)),
                                       "annualized_realized_pct": float(np.mean(values) * 365 * 100)}
    monotonic = (action_utility["0.5"]["annualized_realized_pct"] <
                 action_utility["1.0"]["annualized_realized_pct"] <
                 action_utility["1.5"]["annualized_realized_pct"])

    # Refit on a prefix and compare only windows wholly before the prefix boundary.
    cut = windows[7]["stop"]
    short_data = {k: (v[:cut] if isinstance(v, np.ndarray) and v.ndim and len(v) == len(raw["day_ms"]) else v)
                  for k, v in data.items()}
    short_schedules, short_windows = meta_schedules(short_data, base_daily[:cut], config)
    compare_stop = short_windows[-2]["stop"] if len(short_windows) >= 2 else 0
    truncation_exact = bool(np.array_equal(schedule[:compare_stop],
                                           short_schedules["BOOSTED_META"][:compare_stop]))

    prior = json.loads(OVERLAY_OUT.read_text(encoding="utf-8"))
    cm, bm = prior["champion_identical_window"], prior["models"]["BOOSTED_META"]
    checks = {
        "bootstrap_ci_above_zero": bootstrap["ci95_low_pct"] > 0,
        "window_stability": positive_windows >= 8 and min(half_deltas) > 0,
        "action_monotonicity": bool(monotonic),
        "causal_truncation": truncation_exact,
        "risk_no_worse": bm["max_dd_pct"] <= cm["max_dd_pct"] and bm["es95_daily_pct"] >= cm["es95_daily_pct"],
    }
    payload = {"id": "G010B-BOOSTED-META-AUDIT", "mission": "MISSION-12",
               "contract": str(AUDIT_CONTRACT.relative_to(ROOT)).replace("\\", "/"),
               "paired_block_bootstrap": bootstrap, "paired_windows": paired_windows,
               "positive_windows": int(positive_windows), "half_deltas_annual_pct": half_deltas,
               "action_utility": action_utility, "truncation_compare_stop": int(compare_stop),
               "checks": checks, "verdict": "PASS" if all(checks.values()) else "NO_PASS"}
    AUDIT_OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8")
    print(json.dumps(payload, indent=2, allow_nan=False))
    print(f"wrote {AUDIT_OUT.relative_to(ROOT)}")
    return 0


def utility_main() -> int:
    if not UTILITY_CONTRACT.exists():
        raise RuntimeError("G011 frozen contract missing")
    raw = load_panel(DATA)
    canonical = l035.rep.load_panel()
    config = Config()
    base = l035.run(canonical, gross=0.5, legs=8)
    base_map = {int(day): value / float(base["capital"])
                for day, value in zip(base["_days"], base["_daily_pnl"])}
    base_daily = np.array([base_map.get(int(day), 0.0) for day in raw["day_ms"]])
    data = causal_features(raw)
    schedules, windows = meta_schedules(data, base_daily, config)
    start = windows[0]["start"]
    champion_schedule = np.zeros(len(raw["day_ms"])); champion_schedule[start:] = 1.0
    # G010's 0.5 action is exactly forecast < 0. G011 maps that state to FLAT and
    # maps every non-negative forecast to canonical exposure; it never upsizes.
    utility_schedule = np.where(schedules["BOOSTED_META"] == 0.5, 0.0,
                                np.where(schedules["BOOSTED_META"] > 0, 1.0, 0.0))
    champion_replay = exact_replay(canonical, champion_schedule)
    utility_replay = exact_replay(canonical, utility_schedule)
    champion_daily = aligned_returns(champion_replay, raw["day_ms"])
    utility_daily = aligned_returns(utility_replay, raw["day_ms"])
    champion = replay_metrics(champion_replay, raw["day_ms"], start, windows, config.seed)
    model = replay_metrics(utility_replay, raw["day_ms"], start, windows, config.seed)
    delta = utility_daily[start:] - champion_daily[start:]
    bootstrap = paired_block_bootstrap(delta, config.seed)
    paired = []
    for w in windows:
        values = utility_daily[w["start"]:w["stop"]] - champion_daily[w["start"]:w["stop"]]
        paired.append({"start_day_ms": w["start_day_ms"],
                       "delta_annual_pct": float(np.mean(values) * 365 * 100)})
    half = len(delta) // 2
    half_delta = [float(np.mean(delta[:half]) * 365 * 100),
                  float(np.mean(delta[half:]) * 365 * 100)]
    positive = sum(w["delta_annual_pct"] > 0 for w in paired)
    checks = {
        "return_plus_2pp": model["net_annual_pct"] >= champion["net_annual_pct"] + 2,
        "sharpe_plus_015": (model["sharpe"] or -99) >= (champion["sharpe"] or 99) + 0.15,
        "drawdown_no_worse": model["max_dd_pct"] <= champion["max_dd_pct"],
        "es95_no_worse": model["es95_daily_pct"] >= champion["es95_daily_pct"],
        "eight_of_eleven_windows": positive >= 8,
        "both_half_deltas_positive": min(half_delta) > 0,
        "zero_bootstrap_ruin": model["bootstrap_ruin_probability"] == 0,
        "zero_capacity_breaches": model["capacity_breaches"] == 0,
    }
    payload = {"id": "G011-UTILITY-FLAT-GATE", "mission": "MISSION-12",
               "contract": str(UTILITY_CONTRACT.relative_to(ROOT)).replace("\\", "/"),
               "evidence_class": "TRAIN_INFORMED_PSEUDO_OUT_OF_SAMPLE_SELECTION_CANNOT_PROMOTE",
               "champion_identical_window": champion, "candidate": model,
               "paired_block_bootstrap": bootstrap, "paired_windows": paired,
               "positive_windows": int(positive), "half_deltas_annual_pct": half_delta,
               "action_distribution": {str(x): int(np.sum(utility_schedule == x)) for x in (0.0, 1.0)},
               "checks": checks, "verdict": "CHALLENGER_FOUND_TRAIN_INFORMED" if all(checks.values()) else "NO_PASS"}
    UTILITY_OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8")
    print(json.dumps(payload, indent=2, allow_nan=False))
    print(f"wrote {UTILITY_OUT.relative_to(ROOT)}")
    return 0


def _positioning_object(task: tuple[str, str]) -> dict:
    symbol, day = task
    path = ("/data/futures/um/daily/metrics/"
            f"{symbol}/{symbol}-metrics-{day}.zip")
    for attempt in range(2):
        try:
            connection = getattr(_HTTP_LOCAL, "connection", None)
            if connection is None:
                connection = http.client.HTTPSConnection("data.binance.vision", timeout=20)
                _HTTP_LOCAL.connection = connection
            connection.request("GET", path, headers={"User-Agent": "crypto-futures-research/1"})
            response = connection.getresponse()
            body = response.read()
            if response.status == 404:
                return {"symbol": symbol, "day": day, "status": "NOT_LISTED_OR_MISSING"}
            if response.status != 200:
                raise urllib.error.HTTPError(path, response.status, response.reason,
                                             response.headers, None)
            digest = hashlib.sha256(body).hexdigest()
            with zipfile.ZipFile(io.BytesIO(body)) as archive:
                if archive.testzip() is not None:
                    raise ValueError("ZIP CRC failure")
                names = archive.namelist()
                if len(names) != 1:
                    raise ValueError("unexpected ZIP members")
                with archive.open(names[0]) as raw:
                    rows = list(csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8")))
            if not rows:
                raise ValueError("empty metrics object")
            row = rows[-1]
            values = [float(row[field]) for field in POSITIONING_FIELDS]
            return {"symbol": symbol, "day": day, "status": "OK", "sha256": digest,
                    "bytes": len(body), "rows": len(rows), "last_create_time": row["create_time"],
                    "values": values}
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return {"symbol": symbol, "day": day, "status": "NOT_LISTED_OR_MISSING"}
            if attempt == 1:
                return {"symbol": symbol, "day": day, "status": f"HTTP_{exc.code}"}
        except Exception as exc:
            connection = getattr(_HTTP_LOCAL, "connection", None)
            if connection is not None:
                connection.close()
            _HTTP_LOCAL.connection = None
            if attempt == 1:
                return {"symbol": symbol, "day": day, "status": "ERROR",
                        "error_type": type(exc).__name__}
    raise AssertionError("unreachable")


def positioning_acquire_main() -> int:
    if not POSITIONING_CONTRACT.exists():
        raise RuntimeError("G012 frozen contract missing")
    raw = load_panel(DATA)
    symbols = [str(x) for x in raw["symbols"]]
    first, last = dt.date(2021, 1, 1), dt.date(2024, 12, 31)
    days = []
    current = first
    while current <= last:
        days.append(current.isoformat())
        current += dt.timedelta(days=1)
    tasks = [(symbol, day) for symbol in symbols for day in days]
    results = []
    with ThreadPoolExecutor(max_workers=48) as pool:
        futures = [pool.submit(_positioning_object, task) for task in tasks]
        for number, future in enumerate(as_completed(futures), 1):
            results.append(future.result())
            if number % 2000 == 0:
                print(f"positioning objects {number}/{len(tasks)}", flush=True)
    results.sort(key=lambda x: (x["day"], x["symbol"]))

    POSITIONING_DATA.parent.mkdir(parents=True, exist_ok=True)
    day_index = {str(np.datetime_as_string(np.datetime64(int(ms), "ms"), unit="D")): i
                 for i, ms in enumerate(raw["day_ms"])}
    sym_index = {symbol: i for i, symbol in enumerate(symbols)}
    values = np.full((len(raw["day_ms"]), len(symbols), len(POSITIONING_FIELDS)), np.nan)
    source_lines = []
    counts: dict[str, int] = {}
    coverage = {symbol: 0 for symbol in symbols}
    for result in results:
        status = result["status"]
        counts[status] = counts.get(status, 0) + 1
        clean = {k: v for k, v in result.items() if k != "values"}
        source_lines.append(json.dumps(clean, sort_keys=True))
        if status == "OK" and result["day"] in day_index:
            values[day_index[result["day"]], sym_index[result["symbol"]]] = result["values"]
            coverage[result["symbol"]] += 1
    POSITIONING_SOURCE_MANIFEST.write_text("\n".join(source_lines) + "\n", encoding="utf-8", newline="\n")
    np.savez_compressed(POSITIONING_DATA, day_ms=raw["day_ms"], symbols=raw["symbols"],
                        fields=np.array(POSITIONING_FIELDS), values=values)

    def sha(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {
        "id": "G012-POSITIONING-ACQUISITION", "contract": str(POSITIONING_CONTRACT.relative_to(ROOT)).replace("\\", "/"),
        "source": "data.binance.vision futures/um/daily/metrics", "window": "2021-01-01..2024-12-31",
        "symbols": symbols, "fields": list(POSITIONING_FIELDS), "objects_requested": len(tasks),
        "status_counts": counts, "coverage_days_by_symbol": coverage,
        "derived_path": str(POSITIONING_DATA.relative_to(ROOT)).replace("\\", "/"),
        "derived_sha256": sha(POSITIONING_DATA),
        "source_manifest_path": str(POSITIONING_SOURCE_MANIFEST.relative_to(ROOT)).replace("\\", "/"),
        "source_manifest_sha256": sha(POSITIONING_SOURCE_MANIFEST),
        "sealed_windows_read": False, "credentials_used": False,
    }
    POSITIONING_MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(manifest, indent=2, allow_nan=False))
    print(f"wrote {POSITIONING_DATA.relative_to(ROOT)}")
    return 0


def regime_main() -> int:
    if not REGIME_CONTRACT.exists():
        raise RuntimeError("G013 frozen contract missing")
    raw = load_panel(DATA); canonical = l035.rep.load_panel(); config = Config()
    base = l035.run(canonical, gross=0.5, legs=8)
    base_map = {int(day): value / float(base["capital"])
                for day, value in zip(base["_days"], base["_daily_pnl"])}
    base_daily = np.array([base_map.get(int(day), 0.0) for day in raw["day_ms"]])
    data = causal_features(raw)
    schedule, windows = hidden_regime_schedule(data, base_daily, config)
    if not windows:
        raise RuntimeError("HMM emitted no scored windows")
    start = windows[0]["start"]
    champion_schedule = np.zeros(len(raw["day_ms"])); champion_schedule[start:] = 1.0
    champion_replay = exact_replay(canonical, champion_schedule)
    candidate_replay = exact_replay(canonical, schedule)
    champion_daily = aligned_returns(champion_replay, raw["day_ms"])
    candidate_daily = aligned_returns(candidate_replay, raw["day_ms"])
    champion = replay_metrics(champion_replay, raw["day_ms"], start, windows, config.seed)
    candidate = replay_metrics(candidate_replay, raw["day_ms"], start, windows, config.seed)
    delta = candidate_daily[start:] - champion_daily[start:]
    paired = []
    for w in windows:
        values = candidate_daily[w["start"]:w["stop"]] - champion_daily[w["start"]:w["stop"]]
        paired.append({"start_day_ms": w["start_day_ms"],
                       "delta_annual_pct": float(np.mean(values) * 365 * 100)})
    positive = sum(w["delta_annual_pct"] > 0 for w in paired)
    half = len(delta) // 2
    halves = [float(np.mean(delta[:half]) * 365 * 100),
              float(np.mean(delta[half:]) * 365 * 100)]
    required_windows = max(5, int(np.ceil(0.7 * len(paired))))
    checks = {
        "return_plus_2pp": candidate["net_annual_pct"] >= champion["net_annual_pct"] + 2,
        "sharpe_plus_015": (candidate["sharpe"] or -99) >= (champion["sharpe"] or 99) + 0.15,
        "drawdown_no_worse": candidate["max_dd_pct"] <= champion["max_dd_pct"],
        "es95_no_worse": candidate["es95_daily_pct"] >= champion["es95_daily_pct"],
        "window_stability": positive >= required_windows,
        "both_half_deltas_positive": min(halves) > 0,
        "zero_bootstrap_ruin": candidate["bootstrap_ruin_probability"] == 0,
        "zero_capacity_breaches": candidate["capacity_breaches"] == 0,
    }
    payload = {"id": "G013-HIDDEN-REGIME-UTILITY", "mission": "MISSION-12",
               "contract": str(REGIME_CONTRACT.relative_to(ROOT)).replace("\\", "/"),
               "evidence_class": "TRAIN_INFORMED_PSEUDO_OUT_OF_SAMPLE_SELECTION_CANNOT_PROMOTE",
               "champion_identical_window": champion, "candidate": candidate,
               "paired_block_bootstrap": paired_block_bootstrap(delta, config.seed),
               "paired_windows": paired, "positive_windows": int(positive),
               "required_positive_windows": int(required_windows), "half_deltas_annual_pct": halves,
               "action_distribution": {str(x): int(np.sum(schedule == x)) for x in (0.0, 1.0)},
               "state_diagnostics": windows, "checks": checks,
               "verdict": "CHALLENGER_FOUND_TRAIN_INFORMED" if all(checks.values()) else "NO_PASS"}
    REGIME_OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8")
    print(json.dumps(payload, indent=2, allow_nan=False))
    print(f"wrote {REGIME_OUT.relative_to(ROOT)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("g009", "g010", "g010b", "g011", "g012-acquire", "g013"), default="g009")
    args = parser.parse_args()
    if args.mode == "g010b":
        return audit_main()
    if args.mode == "g011":
        return utility_main()
    if args.mode == "g012-acquire":
        return positioning_acquire_main()
    if args.mode == "g013":
        return regime_main()
    return overlay_main() if args.mode == "g010" else absolute_main()


if __name__ == "__main__":
    raise SystemExit(main())
