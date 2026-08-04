"""Lineage-037: does the Lineage-035 leg effect extend with a larger liquid universe?

L035 found eight legs beats four by 22% at lower drawdown, and that ten legs fails only
because the frozen panel averages 18.17 live symbols. That is a mechanical ceiling. The
extended panel has 65 symbols with bars per day, so the ceiling moves and the question
becomes economic rather than mechanical.

There is a real tension to resolve, not a foregone conclusion:

  MORE NAMES  more independent bets, which is what appears to drive the L035 gain
  THINNER     the added names are less liquid, and the universe rule was already measured to
              be worth 2.41 points a year -- going from the top twenty of forty to all forty
              cost that much. So breadth is not free.

Two knobs, both declared here: the point-in-time universe size N, and the legs per side. Legs
are expressed as a FRACTION of N so the comparison is about breadth rather than about
selectivity drifting with N.

Funding is zeroed UNIFORMLY. The frozen cache carries realised funding for the original forty
symbols only, so including it would advantage the baseline. Lineage-031 set this precedent and
zero-funding retention is above 90%, so it removes little. The baseline is therefore re-run
under the same construction rather than compared against the published 7.49%.

Reads only TRAIN. No sealed split, no credentials, no network.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))
import claude_l021_independent_replay as rep  # noqa: E402
from claude_l029_dispersion_conditional_overlay import (  # noqa: E402
    DRAWDOWN_BUDGET, SEED, bootstrap_p95_drawdown, floors,
)
from claude_l034_short_warmup_gate import EVAL_DAYS, ORIGINS, metrics  # noqa: E402
from claude_intraday_features import daily_aggregates  # noqa: E402
from runtime.marketdata import point_in_time_membership  # noqa: E402

EXTENDED = REPO / "data" / "derived" / "intraday" / "train_15m_panel_extended.npz"
OUT = REPO / "artifacts" / "results" / "m03_lineage_037_universe_scaling.json"

N_SLICES = rep.N_SLICES
EXEC_FIRST_BAR = 2
LOOKBACK, HOLD = 14, 5
WALK_FORWARD_SPLIT = np.datetime64("2023-01-01")

# Declared before running. N is the point-in-time universe; legs are a fraction of it so
# selectivity is held constant while breadth varies.
UNIVERSE_SIZES = [20, 30, 40, 50]
# Legs per SIDE, explicit. The first version expressed these as a fraction of N and the
# mapping put 0.40 at four legs per side, so the grid never reached Lineage-035's eight --
# it tested only configurations NARROWER than the incumbent. Explicit counts remove the
# ambiguity, and 12 is included so a larger universe gets a genuine chance to use it.
LEG_COUNTS = [4, 8, 12]
# Extended DOWN after a diagnostic showed the extended construction carries far higher
# drawdown than the frozen cache, so a 0.30 floor left every configuration outside the
# budget and the primary metric undefined. Applies to every cell symmetrically.
GROSS_LADDER = [0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60]
BASELINE = (20, 8)             # Lineage-035's configuration under this construction


def build_panel(intraday: dict, agg: dict, universe_size: int) -> dict:
    n_days, n_sym = agg["close"].shape
    zeros2 = np.zeros((n_days, n_sym))
    member = point_in_time_membership(agg["qv"], intraday["day_ms"], size=universe_size)
    member &= agg["live"] & np.isfinite(agg["close"]) & np.isfinite(agg["qv"])
    sl = slice(EXEC_FIRST_BAR, EXEC_FIRST_BAR + N_SLICES)
    return {
        "day_ms": intraday["day_ms"], "symbols": intraday["symbols"], "membership": member,
        "close": agg["close"].astype(np.float64), "high": agg["high"].astype(np.float64),
        "low": agg["low"].astype(np.float64), "quote_volume": agg["qv"].astype(np.float64),
        "execution_open": intraday["open"][:, :, sl].astype(np.float64),
        "execution_quote_volume": intraday["quote_volume"][:, :, sl].astype(np.float64),
        "funding_before": zeros2, "funding_during": np.zeros((n_days, n_sym, N_SLICES)),
        "funding_after": zeros2, "cache_sha256": "extended-panel-zero-funding",
    }


def run(panel, gross, legs, scenario=None):
    sc = scenario or rep.Scenario("BASELINE_100K")
    g0, l0, m0 = rep.GROSS_FRACTION_RISK_ON, rep.LEGS_PER_SIDE, rep.MINIMUM_ELIGIBLE_SYMBOLS
    rep.GROSS_FRACTION_RISK_ON = gross
    rep.LEGS_PER_SIDE = legs
    rep.MINIMUM_ELIGIBLE_SYMBOLS = 2 * legs
    try:
        return rep.run(panel, sc, lookback_days=LOOKBACK, hold_days=HOLD, causal_volume=True)
    finally:
        rep.GROSS_FRACTION_RISK_ON, rep.LEGS_PER_SIDE, rep.MINIMUM_ELIGIBLE_SYMBOLS = g0, l0, m0


def main() -> None:
    z = np.load(EXTENDED, allow_pickle=True)
    intraday = {k: z[k] for k in z.files}
    agg = daily_aggregates(intraday)
    dates = intraday["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = agg["close"].shape[0]
    rng = np.random.default_rng(SEED)
    print(f"extended panel {intraday['close'].shape}; symbols with bars per day "
          f"{np.isfinite(intraday['close']).any(axis=2).sum(axis=1).mean():.1f}")

    panels = {}
    for N in UNIVERSE_SIZES:
        p = build_panel(intraday, agg, N)
        panels[N] = p
        print(f"  N={N:2d}: point-in-time universe averages "
              f"{p['membership'].sum(axis=1).mean():5.2f} names/day, "
              f"max {p['membership'].sum(axis=1).max()}")

    bounds = []
    for origin in ORIGINS:
        lo = int(np.searchsorted(dates, np.datetime64(origin)))
        hi = min(lo + EVAL_DAYS, n) - 1
        bounds.append((origin, int(intraday["day_ms"][lo]), int(intraday["day_ms"][hi])))

    def window(r, lo_ms, hi_ms):
        d = r["_days"]
        keep = (d >= lo_ms) & (d <= hi_ms)
        return metrics(r["_daily_pnl"][keep], r["capital"]) if keep.any() else None

    def operating_point(panel, legs):
        ladder = []
        for gross in GROSS_LADDER:
            r = run(panel, gross, legs)
            b = bootstrap_p95_drawdown(r["_daily_pnl"], r["capital"], rng)
            ladder.append({"gross": gross, **metrics(r["_daily_pnl"], r["capital"]), **b,
                           "within_budget_at_p95": bool(b["boot_p95"] <= DRAWDOWN_BUDGET),
                           "campaigns": r["campaigns"]})
        inside = [x for x in ladder if x["within_budget_at_p95"]]
        if not inside:
            return None, ladder, None
        best = max(inside, key=lambda x: x["gross"])
        return best, ladder, run(panel, best["gross"], legs)

    print("\nrisk-honest operating points (largest gross with bootstrap p95 drawdown <= 10%):")
    grid, runs = {}, {}
    for N in UNIVERSE_SIZES:
        for legs in LEG_COUNTS:
            if 2 * legs > N:
                continue
            key = f"N{N}_legs{legs}"
            best, ladder, r = operating_point(panels[N], legs)
            grid[key] = {"universe_size": N, "legs_per_side": legs,
                         "names_held_fraction_of_N": 2 * legs / N,
                         "ladder": ladder, "operating_point": best}
            if best is None:
                print(f"  {key:14s} no gross fits the budget")
                continue
            runs[key] = r
            print(f"  {key:14s} gross {best['gross']:.2f} -> {best['annualized_return']*100:6.2f}%  "
                  f"sharpe {best['daily_sharpe']:5.3f}  p95DD {best['boot_p95']*100:5.2f}%  "
                  f"campaigns {best['campaigns']:4d}")

    base_key = f"N{BASELINE[0]}_legs{BASELINE[1]}"
    base = grid.get(base_key, {}).get("operating_point")
    if base is None:
        raise SystemExit(f"baseline {base_key} has no operating point; cannot compare")
    print(f"\nbaseline under this construction ({base_key}, zero funding): "
          f"{base['annualized_return']*100:.2f}%  sharpe {base['daily_sharpe']:.3f}")

    viable = {k: v for k, v in grid.items() if v["operating_point"]}
    best_key = max(viable, key=lambda k: viable[k]["operating_point"]["annualized_return"])
    print(f"best configuration by risk-honest return: {best_key} at "
          f"{viable[best_key]['operating_point']['annualized_return']*100:.2f}%")

    verification = {}
    if best_key != base_key:
        wins_r, wins_s = [], []
        for origin, lo_ms, hi_ms in bounds:
            a = window(runs[base_key], lo_ms, hi_ms)
            b = window(runs[best_key], lo_ms, hi_ms)
            if not a or not b:
                continue
            wins_r.append(b["annualized_return"] > a["annualized_return"])
            wins_s.append(b["daily_sharpe"] > a["daily_sharpe"])
            verification[origin] = {"baseline": a, "challenger": b,
                                    "challenger_wins_return": bool(wins_r[-1]),
                                    "challenger_wins_sharpe": bool(wins_s[-1])}
        verification["origins_won_return"] = int(sum(wins_r))
        verification["origins_won_sharpe"] = int(sum(wins_s))
        verification["robust_return_all_origins"] = bool(wins_r and all(wins_r))
        verification["robust_sharpe_all_origins"] = bool(wins_s and all(wins_s))
        print(f"  origins won: return {sum(wins_r)}/{len(wins_r)}, "
              f"Sharpe {sum(wins_s)}/{len(wins_s)}")

        r = runs[best_key]
        d = r["_days"].astype("datetime64[ms]").astype("datetime64[D]")
        early = d < WALK_FORWARD_SPLIT
        rb = runs[base_key]
        db = rb["_days"].astype("datetime64[ms]").astype("datetime64[D]")
        eb = db < WALK_FORWARD_SPLIT
        wf = {"challenger": {"in_2020_22": metrics(r["_daily_pnl"][early], r["capital"]),
                             "out_2023_24": metrics(r["_daily_pnl"][~early], r["capital"])},
              "baseline": {"in_2020_22": metrics(rb["_daily_pnl"][eb], rb["capital"]),
                           "out_2023_24": metrics(rb["_daily_pnl"][~eb], rb["capital"])}}
        verification["walk_forward"] = wf
        verification["walk_forward_both_halves_improve"] = bool(
            wf["challenger"]["in_2020_22"]["daily_sharpe"] > wf["baseline"]["in_2020_22"]["daily_sharpe"]
            and wf["challenger"]["out_2023_24"]["daily_sharpe"] > wf["baseline"]["out_2023_24"]["daily_sharpe"])
        print(f"  walk-forward challenger {wf['challenger']['in_2020_22']['daily_sharpe']:.3f}/"
              f"{wf['challenger']['out_2023_24']['daily_sharpe']:.3f}  against baseline "
              f"{wf['baseline']['in_2020_22']['daily_sharpe']:.3f}/"
              f"{wf['baseline']['out_2023_24']['daily_sharpe']:.3f}  "
              f"both improve {verification['walk_forward_both_halves_improve']}")

        legs = grid[best_key]["legs_per_side"]
        N = grid[best_key]["universe_size"]
        suite = {}
        for sc in rep.SCENARIOS:
            rr = run(panels[N], grid[best_key]["operating_point"]["gross"], legs, scenario=sc)
            suite[sc.name] = {k: v for k, v in rr.items() if not k.startswith("_")}
        ok, failed = floors(suite)
        verification["floors_passed"] = ok
        verification["floors_failed"] = failed
        verification["one_million_baseline"] = suite["BASELINE_1M"]["annualized_return"]
        verification["one_million_adverse"] = suite["ADVERSE_1M"]["annualized_return"]
        print(f"  floors {'20/20 PASS' if ok else 'FAIL: ' + ','.join(failed)}   "
              f"$1m {suite['BASELINE_1M']['annualized_return']*100:.2f}%/"
              f"{suite['ADVERSE_1M']['annualized_return']*100:.2f}%")
        print("  NOTE: zero-funding floors are not directly comparable to the frozen suite, "
              "which includes funding. Reported for shape, not as a promotion gate.")

    payload = {
        "lineage": "M03-LINEAGE-037-UNIVERSE-SCALING",
        "question": "does the Lineage-035 leg-diversification effect extend with a larger LIQUID "
                    "universe, or was 8 legs of 20 names the ceiling",
        "panel": {"path": str(EXTENDED.relative_to(REPO)), "symbols": int(agg["close"].shape[1]),
                  "mean_symbols_with_bars_per_day": float(
                      np.isfinite(intraday["close"]).any(axis=2).sum(axis=1).mean())},
        "funding": "zeroed UNIFORMLY; the frozen cache carries funding for the original forty "
                   "only, so including it would advantage the baseline. Baseline re-run under the "
                   "same construction rather than compared against the published 7.49%.",
        "universe_sizes": UNIVERSE_SIZES, "leg_counts": LEG_COUNTS,
        "baseline_key": base_key, "baseline": base,
        "grid": grid, "best_key": best_key,
        "improvement_over_baseline_pct": (
            viable[best_key]["operating_point"]["annualized_return"] / base["annualized_return"] - 1.0
        ) * 100 if base["annualized_return"] else None,
        "verification": verification,
        "prior_from_the_breadth_test": "the earlier 396-symbol breadth test found Sharpe rising to "
                                       "N about 60 then collapsing, and negative out-of-sample at "
                                       "N=250, but it used a proxy engine with no overlay, no "
                                       "netting and a flat cost. This grid lands inside the range "
                                       "it identified as favourable and uses the full engine.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
