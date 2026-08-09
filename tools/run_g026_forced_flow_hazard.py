"""Run the frozen G026 direct forced-flow hazard campaign."""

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
    Config, build_events, daily_returns, load_broad_liquidations,
    load_broad_usdm_panel, metrics, replay,
)
from greenfield.forced_flow_hazard import (  # noqa: E402
    PRICE_VOLUME_FEATURES, build_hazard_rows, run_hazard_variant,
)
from tools.run_g021_coinm_forced_flow import _l035_returns  # noqa: E402


OUT = ROOT / "artifacts" / "results" / "g026_forced_flow_hazard.json"
TRADES = ROOT / "artifacts" / "results" / "g026_forced_flow_hazard_trades.jsonl"


def _classification(values: dict[str, int]) -> dict[str, float | int | None]:
    event_rows = values["up_true"] + values["down_true"]
    return {
        **values,
        "event_prevalence": event_rows / values["rows"] if values["rows"] else None,
        "selected_direction_precision": values["correct"] / values["predicted"] if values["predicted"] else None,
    }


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
    forced_events, _, inherited_substrate = build_events(panel, liquidation, config)
    rows = build_hazard_rows(panel, forced_events)
    candidate_model = run_hazard_variant(rows, panel, config)
    ablation_model = run_hazard_variant(rows, panel, config, PRICE_VOLUME_FEATURES)
    schedule = candidate_model["schedule"]
    variants = {
        "CANDIDATE": replay(schedule, panel, config, config.cost_round_trip),
        "STRESS": replay(schedule, panel, config, config.stress_round_trip),
        "INVERTED": replay(schedule, panel, config, config.cost_round_trip, invert=True),
        "DELAYED_30M": replay(schedule, panel, config, config.cost_round_trip, delay_bars=6),
        "PRICE_VOLUME_ABLATION": replay(ablation_model["schedule"], panel, config, config.cost_round_trip),
    }
    start_bar = config.minimum_training_bars + 6 * 12
    days, candidate_daily = daily_returns(variants["CANDIDATE"], panel, start_bar)
    daily = {"CANDIDATE": candidate_daily}
    for name, result in variants.items():
        if name != "CANDIDATE":
            _, daily[name] = daily_returns(result, panel, start_bar)
    candidate_metrics = metrics(candidate_daily, variants["CANDIDATE"]["trades"])
    window_results = []
    for window in candidate_model["windows"]:
        lo = int(np.searchsorted(days, (window["start_ms"] // 86_400_000) * 86_400_000))
        hi = int(np.searchsorted(days, (window["stop_ms"] // 86_400_000) * 86_400_000, side="right"))
        multiple = float(np.prod(np.maximum(1 + candidate_daily[lo:hi], 1e-12))) if hi > lo else 1.0
        window_results.append({**window, "candidate_multiple": multiple, "positive": multiple > 1})
    candidate_metrics["positive_window_fraction"] = float(
        np.mean([item["positive"] for item in window_results])
    ) if window_results else 0.0
    candidate_metrics["walk_forward_windows"] = window_results
    candidate_metrics["missed_signals"] = int(variants["CANDIDATE"]["missed_signals"])
    candidate_metrics["classification"] = _classification(candidate_model["classification"])
    stress_metrics = metrics(daily["STRESS"], variants["STRESS"]["trades"])
    controls = {
        name: metrics(daily[name], variants[name]["trades"])
        for name in ("PRICE_VOLUME_ABLATION", "INVERTED", "DELAYED_30M")
    }
    controls["PRICE_VOLUME_ABLATION"]["classification"] = _classification(ablation_model["classification"])
    controls["PRICE_VOLUME_ABLATION"]["walk_forward_windows"] = ablation_model["windows"]
    l035_daily = _l035_returns(days)
    combined = l035_daily + candidate_daily
    l035_metrics, combined_metrics = metrics(l035_daily), metrics(combined)
    active = np.abs(candidate_daily) > 1e-12
    correlation = float(np.corrcoef(candidate_daily[active], l035_daily[active])[0, 1]) if active.sum() >= 3 else None
    marginal_log_pp = float((
        np.mean(np.log(np.maximum(1 + combined, 1e-12)))
        - np.mean(np.log(np.maximum(1 + l035_daily, 1e-12)))
    ) * 365 * 100)
    serious = {
        "positive_base_expectancy": candidate_metrics["mean_trade_net_pct"] is not None and candidate_metrics["mean_trade_net_pct"] > 0,
        "positive_stress_expectancy": stress_metrics["mean_trade_net_pct"] is not None and stress_metrics["mean_trade_net_pct"] > 0,
        "geometric_growth_at_least_30pct": candidate_metrics["geometric_annual_pct"] >= 30,
        "sharpe_at_least_1_5": candidate_metrics["sharpe"] >= 1.5,
        "drawdown_at_most_15pct": candidate_metrics["max_drawdown_pct"] <= 15,
        "es_better_than_minus_3pct": candidate_metrics["es95_daily_pct"] > -3,
        "both_halves_positive": candidate_metrics["first_half_multiple"] > 1 and candidate_metrics["second_half_multiple"] > 1,
        "at_least_30_oos_signals": candidate_metrics["trades"] >= 30,
        "positive_windows_at_least_60pct": candidate_metrics["positive_window_fraction"] >= 0.60,
        "oi_funding_growth_increment_at_least_10pp": (
            candidate_metrics["geometric_annual_pct"] >= controls["PRICE_VOLUME_ABLATION"]["geometric_annual_pct"] + 10
        ),
        "oi_funding_es_no_worse": candidate_metrics["es95_daily_pct"] >= controls["PRICE_VOLUME_ABLATION"]["es95_daily_pct"],
        "sign_inversion_negative": controls["INVERTED"]["geometric_annual_pct"] < 0,
        "delay_preserves_positive_expectancy": (
            controls["DELAYED_30M"]["mean_trade_net_pct"] is not None
            and controls["DELAYED_30M"]["mean_trade_net_pct"] > 0
        ),
        "portfolio_log_growth_delta_at_least_15pp": marginal_log_pp >= 15,
        "combined_drawdown_within_2pp": combined_metrics["max_drawdown_pct"] <= l035_metrics["max_drawdown_pct"] + 2,
        "combined_es_no_worse": combined_metrics["es95_daily_pct"] >= l035_metrics["es95_daily_pct"],
        "active_day_abs_correlation_at_most_0_5": correlation is not None and abs(correlation) <= 0.5,
    }
    payload = {
        "id": "G026-FORCED-FLOW-HAZARD",
        "mission": "MISSION-12",
        "evidence_class": "DEVELOPMENT_ONLY_PSEUDO_OUT_OF_SAMPLE; CANNOT_PROMOTE",
        "provenance": {
            "contract": "artifacts/freezes/g026_forced_flow_hazard_contract.json",
            "g021b_manifest_sha256": "d8a16b4e04d92798f045ff38633875f7082f5e0eaed521bf10ce557fb18ed52c",
            "selection_data_opened": False,
        },
        "substrate": {
            **inherited_substrate,
            "hourly_rows": len(rows.x),
            "features": list(rows.feature_names),
            "up_label_rows": int((rows.labels == 1).sum()),
            "down_label_rows": int((rows.labels == 2).sum()),
            "none_label_rows": int((rows.labels == 0).sum()),
        },
        "candidate": candidate_metrics,
        "stress": stress_metrics,
        "controls": controls,
        "portfolio": {
            "L035_SAME_DAYS": l035_metrics,
            "L035_PLUS_G026": combined_metrics,
            "annual_log_growth_delta_pp": marginal_log_pp,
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
        "interpretation_guard": "127 OOS days are insufficient to extrapolate a twelve-month multiple; classification metrics are descriptive only.",
    }
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    TRADES.write_text(
        "".join(json.dumps({key: value for key, value in trade.items() if key != "quantity"}, sort_keys=True) + "\n"
                for trade in variants["CANDIDATE"]["trades"]),
        encoding="utf-8",
    )
    print(json.dumps({
        "substrate": payload["substrate"],
        "candidate": {key: candidate_metrics[key] for key in (
            "final_equity_multiple", "geometric_annual_pct", "sharpe", "max_drawdown_pct",
            "es95_daily_pct", "trades", "mean_trade_net_pct", "aggressive_trades",
            "aggressive_mean_net_pct", "positive_window_fraction", "missed_signals", "classification",
        )},
        "stress_mean_trade_net_pct": stress_metrics["mean_trade_net_pct"],
        "controls": controls,
        "portfolio": payload["portfolio"],
        "gates": payload["gates"],
    }, indent=2, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
