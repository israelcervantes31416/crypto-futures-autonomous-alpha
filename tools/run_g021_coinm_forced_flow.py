"""Run the frozen G021 direct forced-flow campaign."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import binance_cm_liquidation_path
from greenfield.coinm_forced_flow import (
    Config, build_events, daily_returns, learn_schedule, load_liquidations,
    load_usdm_panel, metrics, replay,
)
from tools import claude_l021_independent_replay as rep
from tools import claude_l035_leg_concentration as l035


OUT = ROOT / "artifacts" / "results" / "g021_coinm_forced_flow.json"
TRADES = ROOT / "artifacts" / "results" / "g021_coinm_forced_flow_trades.jsonl"


def _slice_panel_before_2024(panel: dict) -> dict:
    limit = np.datetime64("2024-01-01T00:00:00", "ms").astype(np.int64)
    length = len(panel["day_ms"])
    keep = np.asarray(panel["day_ms"], np.int64) < limit
    out = {}
    for key, value in panel.items():
        if isinstance(value, np.ndarray) and value.ndim and value.shape[0] == length:
            out[key] = value[keep]
        else:
            out[key] = value
    return out


def _l035_returns(days: np.ndarray) -> np.ndarray:
    panel = _slice_panel_before_2024(rep.load_panel())
    result = l035.run(panel, 0.50, 8)
    ldays = np.asarray(result["_days"], np.int64)
    values = np.asarray(result["_daily_pnl"], float) / float(result["capital"])
    lookup = {int(day): float(value) for day, value in zip(ldays, values)}
    return np.array([lookup.get(int(day), 0.0) for day in days], float)


def main() -> int:
    config = Config()
    panel = load_usdm_panel(ROOT / "data" / "derived" / "b33" / "development")
    manifest = json.loads((ROOT / "artifacts" / "results" / "g021_coinm_acquisition_manifest.json").read_text(encoding="utf-8"))
    liquidation = load_liquidations(binance_cm_liquidation_path(), manifest, panel["grid_ms"])
    forced_events, price_events, substrate = build_events(panel, liquidation, config)
    schedule, price_schedule, windows = learn_schedule(forced_events, price_events, panel, config)
    start_bar = config.minimum_training_bars + config.purge_bars

    candidate = replay(schedule, panel, config, config.cost_round_trip)
    stress = replay(schedule, panel, config, config.stress_round_trip)
    inverted = replay(schedule, panel, config, config.cost_round_trip, invert=True)
    delayed = replay(schedule, panel, config, config.cost_round_trip, delay_bars=6)
    price_control = replay(price_schedule, panel, config, config.cost_round_trip)
    days, candidate_daily = daily_returns(candidate, panel, start_bar)
    _, stress_daily = daily_returns(stress, panel, start_bar)
    _, inverted_daily = daily_returns(inverted, panel, start_bar)
    _, delayed_daily = daily_returns(delayed, panel, start_bar)
    _, price_daily = daily_returns(price_control, panel, start_bar)
    l035_daily = _l035_returns(days)
    combined = l035_daily + candidate_daily

    candidate_metrics = metrics(candidate_daily, candidate["trades"])
    window_results = []
    for window in windows:
        lo = int(np.searchsorted(days, (window["start_ms"] // 86_400_000) * 86_400_000))
        hi = int(np.searchsorted(days, (window["stop_ms"] // 86_400_000) * 86_400_000, side="right"))
        multiple = float(np.prod(np.maximum(1 + candidate_daily[lo:hi], 1e-12))) if hi > lo else 1.0
        window_results.append({**window, "candidate_multiple": multiple, "positive": multiple > 1})
    candidate_metrics["positive_window_fraction"] = float(np.mean([item["positive"] for item in window_results])) if window_results else 0.0
    candidate_metrics["walk_forward_windows"] = window_results

    l035_metrics = metrics(l035_daily)
    combined_metrics = metrics(combined)
    active = np.abs(candidate_daily) > 1e-12
    correlation = float(np.corrcoef(candidate_daily[active], l035_daily[active])[0, 1]) if active.sum() >= 3 else None
    delta_log_pp = float((np.mean(np.log(np.maximum(1 + combined, 1e-12))) - np.mean(np.log(np.maximum(1 + l035_daily, 1e-12)))) * 365 * 100)
    serious = {
        "positive_base_expectancy": bool(candidate_metrics["mean_trade_net_pct"] is not None and candidate_metrics["mean_trade_net_pct"] > 0),
        "positive_stress_expectancy": bool(metrics(stress_daily, stress["trades"])["mean_trade_net_pct"] is not None and metrics(stress_daily, stress["trades"])["mean_trade_net_pct"] > 0),
        "geometric_growth_at_least_10pct": candidate_metrics["geometric_annual_pct"] >= 10,
        "sharpe_at_least_1": candidate_metrics["sharpe"] >= 1,
        "drawdown_at_most_15pct": candidate_metrics["max_drawdown_pct"] <= 15,
        "es_better_than_minus_3pct": candidate_metrics["es95_daily_pct"] > -3,
        "both_halves_positive": candidate_metrics["first_half_multiple"] > 1 and candidate_metrics["second_half_multiple"] > 1,
        "at_least_30_oos_trades": candidate_metrics["trades"] >= 30,
        "positive_windows_at_least_60pct": candidate_metrics["positive_window_fraction"] >= 0.60,
        "portfolio_log_growth_delta_at_least_3pp": delta_log_pp >= 3,
        "combined_drawdown_within_2pp": combined_metrics["max_drawdown_pct"] <= l035_metrics["max_drawdown_pct"] + 2,
        "combined_es_no_worse": combined_metrics["es95_daily_pct"] >= l035_metrics["es95_daily_pct"],
        "active_day_abs_correlation_at_most_0_5": correlation is not None and abs(correlation) <= 0.5,
    }
    serious_pass = all(serious.values())
    aggressive_exceptional = bool(
        candidate_metrics["aggressive_trades"] >= 10
        and candidate_metrics["aggressive_mean_net_pct"] is not None
        and candidate_metrics["aggressive_mean_net_pct"] >= 10
    )
    payload = {
        "id": "G021-COINM-FORCED-FLOW",
        "mission": "MISSION-12",
        "evidence_class": "DEVELOPMENT_ONLY_PSEUDO_OUT_OF_SAMPLE; CANNOT_PROMOTE",
        "provenance": {
            "contract": "artifacts/freezes/g021_coinm_forced_flow_contract.json",
            "amendment": "artifacts/freezes/g021_coinm_forced_flow_contract_amendment.json",
            "liquidation_manifest_sha256": "a16c6fecee3c6068baa037d76129eed1ff6c1a647ec57cc4c7d45facf55fa1db",
            "selection_data_opened": False,
        },
        "substrate": substrate,
        "candidate": candidate_metrics,
        "stress": metrics(stress_daily, stress["trades"]),
        "controls": {
            "PRICE_VOLUME_ONLY": metrics(price_daily, price_control["trades"]),
            "INVERTED": metrics(inverted_daily, inverted["trades"]),
            "DELAYED_30M": metrics(delayed_daily, delayed["trades"]),
        },
        "portfolio": {
            "L035_SAME_DAYS": l035_metrics,
            "L035_PLUS_G021": combined_metrics,
            "annual_log_growth_delta_pp": delta_log_pp,
            "active_day_return_correlation": correlation,
            "combined_max_gross": 0.9,
        },
        "gates": {
            "serious": serious,
            "serious_pass": serious_pass,
            "aggressive_exceptional_ceiling": aggressive_exceptional,
            "frontier_system_10x": combined_metrics["geometric_annual_pct"] >= 900,
        },
        "honest_reading": (
            "A useful component need not make 10x alone. Seriousness requires positive stressed standalone economy "
            "and material marginal portfolio growth; the aggressive >=10% mean is reported separately without deleting losses."
        ),
    }
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    TRADES.write_text("".join(json.dumps({key: value for key, value in trade.items() if key not in {"quantity"}}, sort_keys=True) + "\n" for trade in candidate["trades"]), encoding="utf-8")
    summary = {
        "substrate": substrate,
        "candidate": {key: candidate_metrics[key] for key in (
            "geometric_annual_pct", "sharpe", "max_drawdown_pct", "es95_daily_pct", "trades",
            "mean_trade_net_pct", "aggressive_trades", "aggressive_mean_net_pct", "positive_window_fraction",
        )},
        "portfolio": payload["portfolio"],
        "gates": payload["gates"],
    }
    print(json.dumps(summary, indent=2, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
