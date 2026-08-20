"""Run the frozen G023 intraday Coinbase cash/perp dislocation campaign."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import (  # noqa: E402
    binance_cm_liquidation_path,
    broad_forced_flow_paths,
    coinbase_spot_candles_path,
)
from greenfield.coinm_forced_flow import (  # noqa: E402
    BROAD_SYMBOLS_UM, Config, build_events, daily_returns, load_broad_liquidations,
    load_broad_usdm_panel, metrics, replay,
)
from greenfield.intraday_cash_perp_dislocation import (  # noqa: E402
    PRODUCTS, STALE_BARS, add_cash_states, learn_cash_schedule, load_coinbase_panel,
)
from tools.run_g021_coinm_forced_flow import _l035_returns  # noqa: E402


OUT = ROOT / "artifacts" / "results" / "g023_intraday_cash_perp_dislocation.json"
TRADES = ROOT / "artifacts" / "results" / "g023_intraday_cash_perp_dislocation_trades.jsonl"


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _state_trade_metrics(trades: list[dict]) -> dict[str, dict[str, float | int | None]]:
    result = {}
    for state in ("REJECTION_FADE", "CONFIRMATION_FOLLOW"):
        values = np.asarray([trade["net_return"] for trade in trades if trade["cash_state"] == state], float)
        result[state] = {
            "trades": len(values),
            "mean_net_pct": float(values.mean() * 100) if len(values) else None,
            "median_net_pct": float(np.median(values) * 100) if len(values) else None,
            "win_rate": float(np.mean(values > 0)) if len(values) else None,
        }
    return result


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
    coinbase = load_coinbase_panel(coinbase_spot_candles_path("5m"), panel)
    cash_events, cash_diagnostic = add_cash_states(forced_events, panel, coinbase)
    stale_events, stale_diagnostic = add_cash_states(forced_events, panel, coinbase, STALE_BARS)
    schedule, windows = learn_cash_schedule(cash_events, panel, config)
    stale_schedule, stale_windows = learn_cash_schedule(stale_events, panel, config)
    variants = {
        "CANDIDATE": replay(schedule, panel, config, config.cost_round_trip),
        "STRESS": replay(schedule, panel, config, config.stress_round_trip),
        "INVERTED": replay(schedule, panel, config, config.cost_round_trip, invert=True),
        "DELAYED_30M": replay(schedule, panel, config, config.cost_round_trip, delay_bars=6),
        "STALE_CASH_24H": replay(stale_schedule, panel, config, config.cost_round_trip),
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
    candidate_metrics["missed_signals"] = int(variants["CANDIDATE"]["missed_signals"])
    candidate_metrics["by_cash_state"] = _state_trade_metrics(variants["CANDIDATE"]["trades"])

    controls = {
        name: metrics(daily[name], variants[name]["trades"])
        for name in ("STALE_CASH_24H", "INVERTED", "DELAYED_30M")
    }
    controls["STALE_CASH_24H"]["walk_forward_windows"] = stale_windows
    stress_metrics = metrics(daily["STRESS"], variants["STRESS"]["trades"])
    l035_daily = _l035_returns(days)
    combined = l035_daily + candidate_daily
    l035_metrics, combined_metrics = metrics(l035_daily), metrics(combined)
    active = np.abs(candidate_daily) > 1e-12
    correlation = float(np.corrcoef(candidate_daily[active], l035_daily[active])[0, 1]) if active.sum() >= 3 else None
    marginal_log_pp = float((
        np.mean(np.log(np.maximum(1 + combined, 1e-12)))
        - np.mean(np.log(np.maximum(1 + l035_daily, 1e-12)))
    ) * 365 * 100)

    fixed_symbols = {f"{product}USDT" for product in PRODUCTS}
    fixed_indices = {index for index, symbol in enumerate(BROAD_SYMBOLS_UM) if symbol in fixed_symbols}
    g021b_trades = [
        json.loads(line) for line in (ROOT / "artifacts" / "results" / "g021b_broad_forced_flow_trades.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    g021b_fixed_returns = np.asarray([
        trade["net_return"] for trade in g021b_trades if int(trade["symbol"]) in fixed_indices
    ], float)
    serious = {
        "positive_base_expectancy": candidate_metrics["mean_trade_net_pct"] is not None and candidate_metrics["mean_trade_net_pct"] > 0,
        "positive_stress_expectancy": stress_metrics["mean_trade_net_pct"] is not None and stress_metrics["mean_trade_net_pct"] > 0,
        "geometric_growth_at_least_15pct": candidate_metrics["geometric_annual_pct"] >= 15,
        "sharpe_at_least_1_25": candidate_metrics["sharpe"] >= 1.25,
        "drawdown_at_most_15pct": candidate_metrics["max_drawdown_pct"] <= 15,
        "es_better_than_minus_3pct": candidate_metrics["es95_daily_pct"] > -3,
        "both_halves_positive": candidate_metrics["first_half_multiple"] > 1 and candidate_metrics["second_half_multiple"] > 1,
        "at_least_30_oos_signals": candidate_metrics["trades"] >= 30,
        "positive_windows_at_least_60pct": candidate_metrics["positive_window_fraction"] >= 0.60,
        "beats_stale_cash_growth_and_sharpe": (
            candidate_metrics["geometric_annual_pct"] > controls["STALE_CASH_24H"]["geometric_annual_pct"]
            and candidate_metrics["sharpe"] > controls["STALE_CASH_24H"]["sharpe"]
        ),
        "sign_inversion_negative": controls["INVERTED"]["geometric_annual_pct"] < 0,
        "delay_preserves_positive_expectancy": (
            controls["DELAYED_30M"]["mean_trade_net_pct"] is not None
            and controls["DELAYED_30M"]["mean_trade_net_pct"] > 0
        ),
        "portfolio_log_growth_delta_at_least_7pp": marginal_log_pp >= 7,
        "combined_drawdown_within_2pp": combined_metrics["max_drawdown_pct"] <= l035_metrics["max_drawdown_pct"] + 2,
        "combined_es_no_worse": combined_metrics["es95_daily_pct"] >= l035_metrics["es95_daily_pct"],
        "active_day_abs_correlation_at_most_0_5": correlation is not None and abs(correlation) <= 0.5,
    }
    acquisition_manifest = ROOT / "artifacts" / "results" / "g023_coinbase_5m_acquisition_manifest.json"
    payload = {
        "id": "G023-INTRADAY-CASH-PERP-DISLOCATION",
        "mission": "MISSION-12",
        "evidence_class": "DEVELOPMENT_ONLY_PSEUDO_OUT_OF_SAMPLE; CANNOT_PROMOTE",
        "provenance": {
            "contract": "artifacts/freezes/g023_intraday_cash_perp_dislocation_contract.json",
            "coinbase_manifest_sha256": _file_sha256(acquisition_manifest),
            "selection_data_opened": False,
        },
        "substrate": {
            **inherited_substrate,
            "candidate_cash_state": cash_diagnostic,
            "stale_cash_state": stale_diagnostic,
        },
        "candidate": candidate_metrics,
        "stress": stress_metrics,
        "controls": controls,
        "g021b_fixed_eight_reference": {
            "executed_trades": len(g021b_fixed_returns),
            "mean_net_pct": float(g021b_fixed_returns.mean() * 100) if len(g021b_fixed_returns) else None,
            "median_net_pct": float(np.median(g021b_fixed_returns) * 100) if len(g021b_fixed_returns) else None,
        },
        "portfolio": {
            "L035_SAME_DAYS": l035_metrics,
            "L035_PLUS_G023": combined_metrics,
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
    TRADES.write_text(
        "".join(json.dumps({key: value for key, value in trade.items() if key != "quantity"}, sort_keys=True) + "\n"
                for trade in variants["CANDIDATE"]["trades"]),
        encoding="utf-8",
    )
    print(json.dumps({
        "substrate": payload["substrate"],
        "candidate": {key: candidate_metrics[key] for key in (
            "final_equity_multiple", "geometric_annual_pct", "sharpe", "max_drawdown_pct",
            "es95_daily_pct", "trades", "mean_trade_net_pct", "by_cash_state",
            "aggressive_trades", "aggressive_mean_net_pct", "positive_window_fraction", "missed_signals",
        )},
        "stress_mean_trade_net_pct": stress_metrics["mean_trade_net_pct"],
        "controls": controls,
        "portfolio": payload["portfolio"],
        "gates": payload["gates"],
    }, indent=2, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
