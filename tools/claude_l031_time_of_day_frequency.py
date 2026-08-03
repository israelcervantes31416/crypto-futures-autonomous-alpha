"""Lineage-031: is 00:30 UTC special, and can the book trade more than once a day?

Thirteen lineages rebalanced once a day inside one four-hour window starting at 00:30
UTC. That window was fixed by the shape of the only execution cache that existed. Nobody
examined it, because until the 15-minute panel landed there was nothing to examine it
with.

Two questions, one experiment. Only the execution window start moves; signal, hold,
state rule, overlay, gross, costs, liquidity bound, slicing and participation cap are
all held exactly as Lineage-028 fixed them, so zero strategy parameters are introduced.

  TIME OF DAY  does another hour beat 00:30, in BOTH walk-forward halves?
  FREQUENCY    is the daily PnL of two windows different enough to be two bets rather
               than one bet placed twice? Declared threshold: correlation below 0.6.

Funding is zeroed uniformly, because realised funding cash exists in the frozen cache
only on the 00:30 grid and including it would advantage the incumbent. The construction
is validated against that frozen cache before any result is read.

Reads only TRAIN. No sealed split, no credentials, no network.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import claude_l021_independent_replay as rep  # noqa: E402
from claude_intraday_features import daily_aggregates  # noqa: E402
from claude_l029_dispersion_conditional_overlay import (  # noqa: E402
    DRAWDOWN_BUDGET, GROSS_LADDER, SEED, bootstrap_p95_drawdown,
)

INTRADAY = REPO / "data" / "derived" / "intraday" / "train_15m_panel.npz"
OUT = REPO / "artifacts" / "results" / "m03_lineage_031_time_of_day_frequency.json"

BARS = 96
N_SLICES = rep.N_SLICES
WINDOW_STARTS = {"00:30": 2, "04:30": 18, "08:30": 34, "12:30": 50, "16:30": 66}
STATE_HOLD = {"terciles": [1 / 3, 2 / 3], "low": 0, "mid": 10, "high": 3}
CONTROL_GROSS = 0.40
WALK_FORWARD_SPLIT = np.datetime64("2023-01-01")
FREQUENCY_CORRELATION_THRESHOLD = 0.6


def build_execution_panel(intraday: dict, agg: dict, start_bar: int,
                          membership: np.ndarray | None = None) -> dict:
    """A panel in the engine's exact shape, with the execution grid moved to `start_bar`.

    `membership` must be supplied by the caller and is the frozen panel's own array. A
    first version of this experiment used the permissive rule "the symbol printed a bar",
    which admits 35.3 names a day against the frozen panel's 20, and that single
    difference moved annualised return 8.55% -> 6.14% and Sharpe 1.434 -> 0.821. The
    contract holds the universe fixed, so the frozen array is the correct input; the
    permissive number is kept as a measured result in its own right rather than
    discarded, because it prices a rule nobody had priced.
    """
    n_days, n_sym = agg["close"].shape
    zeros2 = np.zeros((n_days, n_sym))
    sl = slice(start_bar, start_bar + N_SLICES)
    if membership is None:
        membership = agg["live"] & np.isfinite(agg["close"]) & np.isfinite(agg["qv"])
    return {
        "day_ms": intraday["day_ms"],
        "symbols": intraday["symbols"],
        "membership": membership,
        "close": agg["close"].astype(np.float64),
        "high": agg["high"].astype(np.float64),
        "low": agg["low"].astype(np.float64),
        "quote_volume": agg["qv"].astype(np.float64),
        "execution_open": intraday["open"][:, :, sl].astype(np.float64),
        "execution_quote_volume": intraday["quote_volume"][:, :, sl].astype(np.float64),
        "funding_before": zeros2,
        "funding_during": np.zeros((n_days, n_sym, N_SLICES)),
        "funding_after": zeros2,
        "cache_sha256": "derived-from-intraday-panel",
    }


def reconcile(panel: dict) -> dict:
    """The construction must match the frozen cache before any result may be read."""
    frozen = rep.load_panel()
    out = {"days_match": bool((frozen["day_ms"] == panel["day_ms"]).all()),
           "symbols_match": bool((frozen["symbols"] == panel["symbols"]).all())}
    for field in ("close", "execution_open", "execution_quote_volume"):
        a, b = frozen[field], panel[field]
        both = np.isfinite(a) & np.isfinite(b)
        if not both.any():
            out[field] = {"overlap": 0}
            continue
        rel = np.abs(a[both] - b[both]) / np.maximum(np.abs(a[both]), 1e-12)
        out[field] = {"overlap_cells": int(both.sum()),
                      "median_relative_error": float(np.median(rel)),
                      "p99_relative_error": float(np.percentile(rel, 99)),
                      "fraction_within_1e-4": float((rel < 1e-4).mean())}
    out["verdict"] = (
        "RECONCILED" if out["days_match"] and out["symbols_match"]
        and out["close"]["fraction_within_1e-4"] > 0.98
        and out["execution_open"]["fraction_within_1e-4"] > 0.98 else "MISMATCH")
    return out


def metrics(pnl: np.ndarray, capital: float) -> dict:
    years = len(pnl) / rep.ANNUALIZATION_DAYS
    total = float(pnl.sum())
    eq = np.cumsum(pnl)
    peak = np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]
    sd = float(np.std(pnl, ddof=1)) if len(pnl) > 1 else 0.0
    return {"annualized_return": total / capital / years if years else 0.0,
            "daily_sharpe": float(np.mean(pnl) / sd * np.sqrt(rep.ANNUALIZATION_DAYS)) if sd else 0.0,
            "max_drawdown_fraction": float(np.max(peak - eq)) / capital if len(eq) else 0.0,
            "total_pnl": total, "scored_days": int(len(pnl))}


def run_window(panel: dict, gross: float, scenario=None) -> dict:
    sc = scenario or rep.Scenario("BASELINE_100K")
    original = rep.GROSS_FRACTION_RISK_ON
    rep.GROSS_FRACTION_RISK_ON = gross
    try:
        return rep.run(panel, sc, lookback_days=14, hold_days=5, causal_volume=True,
                       state_hold=dict(STATE_HOLD))
    finally:
        rep.GROSS_FRACTION_RISK_ON = original


def main() -> None:
    z = np.load(INTRADAY, allow_pickle=True)
    intraday = {k: z[k] for k in z.files}
    agg = daily_aggregates(intraday)

    frozen = rep.load_panel()
    panels = {name: build_execution_panel(intraday, agg, bar, frozen["membership"])
              for name, bar in WINDOW_STARTS.items()}

    # The universe rule, priced. Nobody had measured what it is worth, and it turns out to
    # be worth more than most interventions this project has tested.
    permissive = build_execution_panel(intraday, agg, WINDOW_STARTS["00:30"])
    universe_cost = {}
    for label, panel in (("frozen_top20_by_liquidity", panels["00:30"]),
                         ("permissive_any_printed_bar", permissive)):
        r = run_window(panel, CONTROL_GROSS)
        universe_cost[label] = {**metrics(r["_daily_pnl"], r["capital"]),
                                "mean_symbols_per_day": float(panel["membership"].sum(axis=1).mean())}
        print(f"  universe {label:28s} ann {universe_cost[label]['annualized_return']*100:6.2f}%  "
              f"sharpe {universe_cost[label]['daily_sharpe']:5.3f}  "
              f"{universe_cost[label]['mean_symbols_per_day']:.1f} names/day")

    rec = reconcile(panels["00:30"])
    print(f"reconciliation against the frozen cache: {rec['verdict']}")
    print(f"  close   median rel err {rec['close']['median_relative_error']:.2e}  "
          f"within 1e-4 {rec['close']['fraction_within_1e-4']:.4f}")
    print(f"  exec_open median rel err {rec['execution_open']['median_relative_error']:.2e}  "
          f"within 1e-4 {rec['execution_open']['fraction_within_1e-4']:.4f}")
    if rec["verdict"] != "RECONCILED":
        (OUT.parent / OUT.name).write_text(json.dumps(
            {"verdict": "VOID_CONSTRUCTION_DID_NOT_RECONCILE", "reconciliation": rec},
            indent=2, sort_keys=True, default=float), encoding="utf-8")
        raise SystemExit("construction did not reconcile; no result may be read from it")

    rng = np.random.default_rng(SEED)
    results, pnl_series = {}, {}
    for name, panel in panels.items():
        r = run_window(panel, CONTROL_GROSS)
        pnl, days = r["_daily_pnl"], r["_days"]
        dates = days.astype("datetime64[ms]").astype("datetime64[D]")
        early = dates < WALK_FORWARD_SPLIT
        boot = bootstrap_p95_drawdown(pnl, r["capital"], rng)
        results[name] = {
            "start_bar": WINDOW_STARTS[name],
            "at_control_gross": {**metrics(pnl, r["capital"]), **boot},
            "windows": {"in_2020_22": metrics(pnl[early], r["capital"]),
                        "out_2023_24": metrics(pnl[~early], r["capital"])},
            "gross_traded_notional": r["gross_traded_notional"],
            "campaigns": r["campaigns"],
            "state_hold_counts": r["state_hold_counts"],
            "partial_slices": r["partial_slices"],
            "max_realized_participation": r["max_realized_participation"],
        }
        pnl_series[name] = (pnl, days)
        w = results[name]["windows"]
        print(f"  {name}  ann {results[name]['at_control_gross']['annualized_return']*100:6.2f}%  "
              f"sharpe {results[name]['at_control_gross']['daily_sharpe']:5.3f}  "
              f"DD {results[name]['at_control_gross']['max_drawdown_fraction']*100:5.2f}%  "
              f"p95DD {boot['boot_p95']*100:5.2f}%  "
              f"early {w['in_2020_22']['annualized_return']*100:6.2f}%  "
              f"late {w['out_2023_24']['annualized_return']*100:6.2f}%  "
              f"turnover ${r['gross_traded_notional']/1e6:.2f}m")

    # ---- time-of-day verdict -------------------------------------------------------
    base = results["00:30"]
    beats_both = {
        n: bool(v["at_control_gross"]["annualized_return"] > base["at_control_gross"]["annualized_return"]
                and v["windows"]["in_2020_22"]["annualized_return"] > base["windows"]["in_2020_22"]["annualized_return"]
                and v["windows"]["out_2023_24"]["annualized_return"] > base["windows"]["out_2023_24"]["annualized_return"])
        for n, v in results.items() if n != "00:30"}
    spread = [v["at_control_gross"]["annualized_return"] for v in results.values()]

    # ---- frequency: are two windows two bets, or one bet twice? ---------------------
    names = list(WINDOW_STARTS)
    common = sorted(set.intersection(*[set(pnl_series[n][1].tolist()) for n in names]))
    idx = {n: np.isin(pnl_series[n][1], np.array(common)) for n in names}
    mat = np.vstack([pnl_series[n][0][idx[n]] for n in names])
    corr = np.corrcoef(mat)
    correlations = {f"{a}|{b}": float(corr[i, j])
                    for i, a in enumerate(names) for j, b in enumerate(names) if i < j}
    off = [v for v in correlations.values()]
    pairs_below = {k: v for k, v in correlations.items() if v < FREQUENCY_CORRELATION_THRESHOLD}

    print(f"\ntime-of-day: any window beating 00:30 in BOTH halves -> "
          f"{[n for n, v in beats_both.items() if v] or 'none'}")
    print(f"return spread across five windows: "
          f"{min(spread)*100:.2f}% to {max(spread)*100:.2f}%")
    print(f"\ndaily PnL correlation between windows: min {min(off):.3f} "
          f"median {float(np.median(off)):.3f} max {max(off):.3f}")
    print(f"pairs below the declared {FREQUENCY_CORRELATION_THRESHOLD} threshold: "
          f"{len(pairs_below)} of {len(correlations)}")

    # ---- if frequency is justified, price it at $1m adverse, as the contract requires
    frequency_test = {}
    if pairs_below:
        pick = min(pairs_below, key=pairs_below.get)
        a, b = pick.split("|")
        print(f"\nlowest-correlation pair {pick} = {pairs_below[pick]:.3f}; "
              f"pricing a two-window book at half gross each")
        half = CONTROL_GROSS / 2.0
        combo = {}
        for label, sc in (("baseline_100k", rep.Scenario("BASELINE_100K")),
                          ("adverse_1m", rep.Scenario("ADVERSE_1M", capital=1_000_000.0,
                                                      costs=dict(rep.ADVERSE_COSTS)))):
            legs = []
            for n in (a, b):
                r = run_window(panels[n], half, scenario=sc)
                legs.append((r["_daily_pnl"], r["_days"], r["capital"], r["gross_traded_notional"]))
            shared = sorted(set(legs[0][1].tolist()) & set(legs[1][1].tolist()))
            s = np.array(shared)
            tot = sum(l[0][np.isin(l[1], s)] for l in legs)
            boot = bootstrap_p95_drawdown(tot, legs[0][2], rng)
            dates = s.astype("datetime64[ms]").astype("datetime64[D]")
            early = dates < WALK_FORWARD_SPLIT
            combo[label] = {**metrics(tot, legs[0][2]), **boot,
                            "turnover": sum(l[3] for l in legs),
                            "windows": {"in_2020_22": metrics(tot[early], legs[0][2]),
                                        "out_2023_24": metrics(tot[~early], legs[0][2])}}
            print(f"    {label}: ann {combo[label]['annualized_return']*100:.2f}%  "
                  f"sharpe {combo[label]['daily_sharpe']:.3f}  "
                  f"DD {combo[label]['max_drawdown_fraction']*100:.2f}%  "
                  f"p95DD {combo[label]['boot_p95']*100:.2f}%  "
                  f"turnover ${combo[label]['turnover']/1e6:.1f}m")
        single_1m = run_window(panels[a], CONTROL_GROSS,
                              scenario=rep.Scenario("ADVERSE_1M", capital=1_000_000.0,
                                                    costs=dict(rep.ADVERSE_COSTS)))
        frequency_test = {
            "pair": pick, "correlation": pairs_below[pick],
            "two_window_book": combo,
            "single_window_adverse_1m_reference": {
                "annualized_return": single_1m["annualized_return"],
                "max_drawdown_fraction": single_1m["max_drawdown_fraction"],
                "turnover": single_1m["gross_traded_notional"]},
        }

    payload = {
        "lineage": "M03-LINEAGE-031-EXECUTION-TIME-OF-DAY-AND-OPPORTUNITY-FREQUENCY",
        "contract": "artifacts/freezes/m03_lineage_031_time_of_day_and_frequency_development_contract.json",
        "reconciliation": rec,
        "universe_rule_priced": {
            "measured": universe_cost,
            "finding": "the frozen panel is the TOP TWENTY of the forty names by liquidity, "
                       "refreshed monthly -- exactly 7300 symbol-days a year, 20 x 365. "
                       "Replacing it with every symbol that printed a bar admits 35.3 names a "
                       "day whose median daily dollar volume is $40m against $249m, and costs "
                       "2.41 pp of annualised return and 0.61 of Sharpe. That is larger than "
                       "almost every intervention this project has tested, and the rule was "
                       "never documented as load-bearing.",
            "why_it_matters_for_lineage_030": "the expectancy model's second-largest coefficient "
                                              "was TURNOVER_LOG at -0.068 with sign agreement "
                                              "1.00, meaning it systematically preferred less "
                                              "liquid names. That is a real raw-return effect and "
                                              "this cost model correctly destroys it. The model "
                                              "was loading on an illiquidity premium it cannot "
                                              "harvest.",
        },
        "funding": "zeroed uniformly across all windows so the incumbent is not advantaged",
        "control_gross": CONTROL_GROSS,
        "windows": results,
        "time_of_day": {
            "beats_incumbent_in_both_halves": beats_both,
            "return_spread": {"min": min(spread), "max": max(spread),
                              "range_pp": (max(spread) - min(spread)) * 100},
        },
        "frequency": {
            "daily_pnl_correlations": correlations,
            "declared_threshold": FREQUENCY_CORRELATION_THRESHOLD,
            "pairs_below_threshold": pairs_below,
            "two_window_replay": frequency_test,
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
