"""Run frozen G021B broad replication without changing G021 mechanics."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import (  # noqa: E402
    binance_cm_liquidation_path,
    broad_forced_flow_paths,
)
from greenfield.coinm_forced_flow import (  # noqa: E402
    Config, build_events, daily_returns, learn_schedule, load_broad_liquidations,
    load_broad_usdm_panel, metrics, replay,
)
from tools.run_g021_coinm_forced_flow import _l035_returns  # noqa: E402


OUT = ROOT / "artifacts" / "results" / "g021b_broad_forced_flow.json"
TRADES = ROOT / "artifacts" / "results" / "g021b_broad_forced_flow_trades.jsonl"


def main() -> int:
    config = Config()
    broad_root = broad_forced_flow_paths()
    panel = load_broad_usdm_panel(ROOT / "data" / "derived" / "b33" / "development", broad_root)
    g021_manifest = json.loads((ROOT / "artifacts" / "results" / "g021_coinm_acquisition_manifest.json").read_text(encoding="utf-8"))
    broad_manifest = json.loads((ROOT / "artifacts" / "results" / "g021b_acquisition_manifest.json").read_text(encoding="utf-8"))
    liquidation = load_broad_liquidations(
        binance_cm_liquidation_path(), g021_manifest,
        broad_root, broad_manifest, panel,
    )
    forced_events, price_events, substrate = build_events(panel, liquidation, config)
    schedule, price_schedule, windows = learn_schedule(forced_events, price_events, panel, config)
    start_bar = config.minimum_training_bars + config.purge_bars
    variants = {
        "CANDIDATE": replay(schedule, panel, config, config.cost_round_trip),
        "STRESS": replay(schedule, panel, config, config.stress_round_trip),
        "INVERTED": replay(schedule, panel, config, config.cost_round_trip, invert=True),
        "DELAYED_30M": replay(schedule, panel, config, config.cost_round_trip, delay_bars=6),
        "PRICE_VOLUME_ONLY": replay(price_schedule, panel, config, config.cost_round_trip),
    }
    days, candidate_daily = daily_returns(variants["CANDIDATE"], panel, start_bar)
    daily = {"CANDIDATE": candidate_daily}
    for name, result in variants.items():
        if name == "CANDIDATE":
            continue
        _, daily[name] = daily_returns(result, panel, start_bar)
    l035_daily = _l035_returns(days)
    combined = l035_daily + candidate_daily
    candidate_metrics = metrics(candidate_daily, variants["CANDIDATE"]["trades"])
    window_results = []
    for window in windows:
        lo = int(np.searchsorted(days, (window["start_ms"] // 86_400_000) * 86_400_000))
        hi = int(np.searchsorted(days, (window["stop_ms"] // 86_400_000) * 86_400_000, side="right"))
        multiple = float(np.prod(np.maximum(1 + candidate_daily[lo:hi], 1e-12))) if hi > lo else 1.0
        window_results.append({**window, "candidate_multiple": multiple, "positive": multiple > 1})
    candidate_metrics["positive_window_fraction"] = float(np.mean([item["positive"] for item in window_results])) if window_results else 0.0
    candidate_metrics["walk_forward_windows"] = window_results
    l035_metrics, combined_metrics = metrics(l035_daily), metrics(combined)
    stress_metrics = metrics(daily["STRESS"], variants["STRESS"]["trades"])
    active = np.abs(candidate_daily) > 1e-12
    correlation = float(np.corrcoef(candidate_daily[active], l035_daily[active])[0, 1]) if active.sum() >= 3 else None
    delta_log_pp = float((np.mean(np.log(np.maximum(1 + combined, 1e-12))) - np.mean(np.log(np.maximum(1 + l035_daily, 1e-12)))) * 365 * 100)
    serious = {
        "positive_base_expectancy": candidate_metrics["mean_trade_net_pct"] is not None and candidate_metrics["mean_trade_net_pct"] > 0,
        "positive_stress_expectancy": stress_metrics["mean_trade_net_pct"] is not None and stress_metrics["mean_trade_net_pct"] > 0,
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
    narrow = json.loads((ROOT / "artifacts" / "results" / "g021_coinm_forced_flow.json").read_text(encoding="utf-8"))
    payload = {
        "id": "G021B-BROAD-COINM-FORCED-FLOW",
        "mission": "MISSION-12",
        "evidence_class": "DEVELOPMENT_ONLY_PSEUDO_OUT_OF_SAMPLE; CANNOT_PROMOTE",
        "provenance": {
            "contract": "artifacts/freezes/g021b_broad_forced_flow_contract.json",
            "broad_manifest_sha256": "d8a16b4e04d92798f045ff38633875f7082f5e0eaed521bf10ce557fb18ed52c",
            "selection_data_opened": False,
        },
        "substrate": substrate,
        "narrow_reference": {
            "events": narrow["substrate"]["forced_events_after_cooldown"],
            "oos_trades": narrow["candidate"]["trades"],
            "mean_trade_net_pct": narrow["candidate"]["mean_trade_net_pct"],
            "portfolio_log_delta_pp": narrow["portfolio"]["annual_log_growth_delta_pp"],
        },
        "candidate": candidate_metrics,
        "stress": stress_metrics,
        "controls": {name: metrics(daily[name], variants[name]["trades"]) for name in ("PRICE_VOLUME_ONLY", "INVERTED", "DELAYED_30M")},
        "portfolio": {
            "L035_SAME_DAYS": l035_metrics,
            "L035_PLUS_G021B": combined_metrics,
            "annual_log_growth_delta_pp": delta_log_pp,
            "active_day_return_correlation": correlation,
            "combined_max_gross": 0.9,
        },
        "gates": {
            "serious": serious,
            "serious_pass": all(serious.values()),
            "aggressive_exceptional_ceiling": bool(
                candidate_metrics["aggressive_trades"] >= 10
                and candidate_metrics["aggressive_mean_net_pct"] is not None
                and candidate_metrics["aggressive_mean_net_pct"] >= 10
            ),
            "frontier_system_10x": combined_metrics["geometric_annual_pct"] >= 900,
        },
    }
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    TRADES.write_text("".join(json.dumps({key: value for key, value in trade.items() if key != "quantity"}, sort_keys=True) + "\n" for trade in variants["CANDIDATE"]["trades"]), encoding="utf-8")
    print(json.dumps({
        "substrate": substrate,
        "candidate": {key: candidate_metrics[key] for key in (
            "geometric_annual_pct", "sharpe", "max_drawdown_pct", "es95_daily_pct", "trades",
            "mean_trade_net_pct", "aggressive_trades", "aggressive_mean_net_pct", "positive_window_fraction",
        )},
        "stress_mean_trade_net_pct": stress_metrics["mean_trade_net_pct"],
        "portfolio": payload["portfolio"],
        "controls": payload["controls"],
        "gates": payload["gates"],
    }, indent=2, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
