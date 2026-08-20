"""Run the frozen G022 systemic forced-flow basket experiment."""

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
    load_broad_usdm_panel, metrics,
)
from greenfield.systemic_forced_flow_basket import (  # noqa: E402
    cluster_events, learn_cluster_schedule, replay_cluster_baskets,
)
from tools.run_g021_coinm_forced_flow import _l035_returns  # noqa: E402


OUT = ROOT / "artifacts" / "results" / "g022_systemic_forced_flow_basket.json"
TRADES = ROOT / "artifacts" / "results" / "g022_systemic_forced_flow_basket_trades.jsonl"


def _annual_log_rate(multiple: float, days: int) -> float:
    return float(np.log(max(multiple, 1e-12)) * 365 / days * 100)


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
    forced_events, price_events, inherited_substrate = build_events(panel, liquidation, config)
    forced_clusters = cluster_events(forced_events, len(panel["grid_ms"]))
    price_clusters = cluster_events(price_events, len(panel["grid_ms"]))
    schedule, price_schedule, windows = learn_cluster_schedule(forced_clusters, price_clusters, panel, config)
    variants = {
        "CANDIDATE": replay_cluster_baskets(schedule, panel, config, config.cost_round_trip),
        "STRESS": replay_cluster_baskets(schedule, panel, config, config.stress_round_trip),
        "INVERTED": replay_cluster_baskets(schedule, panel, config, config.cost_round_trip, invert=True),
        "DELAYED_30M": replay_cluster_baskets(schedule, panel, config, config.cost_round_trip, delay_bars=6),
        "PRICE_VOLUME_ONLY": replay_cluster_baskets(price_schedule, panel, config, config.cost_round_trip),
    }
    start_bar = config.minimum_training_bars + config.purge_bars
    days, candidate_daily = daily_returns(variants["CANDIDATE"], panel, start_bar)
    daily = {"CANDIDATE": candidate_daily}
    for name, result in variants.items():
        if name != "CANDIDATE":
            _, daily[name] = daily_returns(result, panel, start_bar)

    candidate_metrics = metrics(candidate_daily, variants["CANDIDATE"]["trades"])
    window_results = []
    for window in windows:
        lo = int(np.searchsorted(days, (window["start_ms"] // 86_400_000) * 86_400_000))
        hi = int(np.searchsorted(days, (window["stop_ms"] // 86_400_000) * 86_400_000, side="right"))
        multiple = float(np.prod(np.maximum(1 + candidate_daily[lo:hi], 1e-12))) if hi > lo else 1.0
        window_results.append({**window, "candidate_multiple": multiple, "positive": multiple > 1})
    candidate_metrics["positive_window_fraction"] = float(
        np.mean([item["positive"] for item in window_results])
    ) if window_results else 0.0
    candidate_metrics["walk_forward_windows"] = window_results
    candidate_metrics["executed_legs"] = int(sum(trade["executed_legs"] for trade in variants["CANDIDATE"]["trades"]))
    candidate_metrics["missed_clusters"] = int(variants["CANDIDATE"]["missed_clusters"])
    candidate_metrics["missing_entry_legs"] = int(variants["CANDIDATE"]["missing_entry_legs"])

    l035_daily = _l035_returns(days)
    combined = l035_daily + candidate_daily
    l035_metrics = metrics(l035_daily)
    combined_metrics = metrics(combined)
    active = np.abs(candidate_daily) > 1e-12
    correlation = float(np.corrcoef(candidate_daily[active], l035_daily[active])[0, 1]) if active.sum() >= 3 else None
    marginal_log_pp = float((
        np.mean(np.log(np.maximum(1 + combined, 1e-12)))
        - np.mean(np.log(np.maximum(1 + l035_daily, 1e-12)))
    ) * 365 * 100)

    g021b = json.loads((ROOT / "artifacts" / "results" / "g021b_broad_forced_flow.json").read_text(encoding="utf-8"))
    g021b_metrics = g021b["candidate"]
    g022_log = _annual_log_rate(candidate_metrics["final_equity_multiple"], candidate_metrics["days"])
    g021b_log = _annual_log_rate(g021b_metrics["final_equity_multiple"], g021b_metrics["days"])
    incremental_log_pp = g022_log - g021b_log
    es_improvement_pp = candidate_metrics["es95_daily_pct"] - g021b_metrics["es95_daily_pct"]
    incremental_pass = incremental_log_pp >= 3 or (es_improvement_pp >= 0.25 and incremental_log_pp >= -1)
    stress_metrics = metrics(daily["STRESS"], variants["STRESS"]["trades"])
    serious = {
        "positive_base_expectancy": candidate_metrics["mean_trade_net_pct"] is not None and candidate_metrics["mean_trade_net_pct"] > 0,
        "positive_stress_expectancy": stress_metrics["mean_trade_net_pct"] is not None and stress_metrics["mean_trade_net_pct"] > 0,
        "geometric_growth_at_least_10pct": candidate_metrics["geometric_annual_pct"] >= 10,
        "sharpe_at_least_1": candidate_metrics["sharpe"] >= 1,
        "drawdown_at_most_15pct": candidate_metrics["max_drawdown_pct"] <= 15,
        "es_better_than_minus_3pct": candidate_metrics["es95_daily_pct"] > -3,
        "both_halves_positive": candidate_metrics["first_half_multiple"] > 1 and candidate_metrics["second_half_multiple"] > 1,
        "at_least_20_oos_independent_clusters": candidate_metrics["trades"] >= 20,
        "positive_windows_at_least_60pct": candidate_metrics["positive_window_fraction"] >= 0.60,
        "incremental_vs_g021b": incremental_pass,
        "portfolio_log_growth_delta_at_least_5pp": marginal_log_pp >= 5,
        "combined_drawdown_within_2pp": combined_metrics["max_drawdown_pct"] <= l035_metrics["max_drawdown_pct"] + 2,
        "combined_es_no_worse": combined_metrics["es95_daily_pct"] >= l035_metrics["es95_daily_pct"],
        "active_day_abs_correlation_at_most_0_5": correlation is not None and abs(correlation) <= 0.5,
    }
    cluster_sizes = np.asarray([cluster["member_count"] for cluster in forced_clusters], int)
    payload = {
        "id": "G022-SYSTEMIC-FORCED-FLOW-BASKET",
        "mission": "MISSION-12",
        "evidence_class": "DEVELOPMENT_ONLY_PSEUDO_OUT_OF_SAMPLE; CANNOT_PROMOTE",
        "provenance": {
            "contract": "artifacts/freezes/g022_systemic_forced_flow_basket_contract.json",
            "g021b_manifest_sha256": "d8a16b4e04d92798f045ff38633875f7082f5e0eaed521bf10ce557fb18ed52c",
            "selection_data_opened": False,
        },
        "substrate": {
            **inherited_substrate,
            "forced_clusters_at_least_two_members": len(forced_clusters),
            "price_clusters_at_least_two_members": len(price_clusters),
            "forced_cluster_member_median": float(np.median(cluster_sizes)) if len(cluster_sizes) else None,
            "forced_cluster_member_max": int(cluster_sizes.max()) if len(cluster_sizes) else None,
        },
        "candidate": candidate_metrics,
        "stress": stress_metrics,
        "controls": {
            name: metrics(daily[name], variants[name]["trades"])
            for name in ("PRICE_VOLUME_ONLY", "INVERTED", "DELAYED_30M")
        },
        "incremental_vs_g021b": {
            "g022_annual_log_rate_pct": g022_log,
            "g021b_annual_log_rate_pct": g021b_log,
            "annual_log_growth_delta_pp": incremental_log_pp,
            "es95_improvement_pp": es_improvement_pp,
            "gate_pass": incremental_pass,
        },
        "portfolio": {
            "L035_SAME_DAYS": l035_metrics,
            "L035_PLUS_G022": combined_metrics,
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
        "interpretation_guard": "127 OOS days are insufficient to extrapolate a twelve-month multiple.",
    }
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    clean_trades = []
    for trade in variants["CANDIDATE"]["trades"]:
        clean_trades.append({
            key: value for key, value in trade.items()
            if key not in {"positions", "leg_records"}
        })
    TRADES.write_text(
        "".join(json.dumps(trade, sort_keys=True) + "\n" for trade in clean_trades),
        encoding="utf-8",
    )
    print(json.dumps({
        "substrate": payload["substrate"],
        "candidate": {key: candidate_metrics[key] for key in (
            "final_equity_multiple", "geometric_annual_pct", "sharpe", "max_drawdown_pct",
            "es95_daily_pct", "trades", "executed_legs", "mean_trade_net_pct",
            "aggressive_trades", "aggressive_mean_net_pct", "positive_window_fraction",
            "missed_clusters", "missing_entry_legs",
        )},
        "stress_mean_cluster_net_pct": stress_metrics["mean_trade_net_pct"],
        "incremental_vs_g021b": payload["incremental_vs_g021b"],
        "portfolio": payload["portfolio"],
        "controls": payload["controls"],
        "gates": payload["gates"],
    }, indent=2, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
