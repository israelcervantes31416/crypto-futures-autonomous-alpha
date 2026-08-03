"""Make the standing candidate live-eligible: 281 days of warmup down to 30.

Lineage-026 and Lineage-028 define their state as the trailing 252-day percentile
rank of 28-day average pairwise correlation. That needs roughly 281 days of history
before it emits a single decision. The only history this project may use going
forward is post-seal, and post-seal there are about thirty days. So the standing
candidate cannot be operated at all -- not in Demo, not in shadow, not on paper.
PROJECT_STATE records this as a declared limitation and the forward log has been
running Lineage-024's simpler rule instead, which is evidence about the wrong thing.

MISSION-07 section 10 names the fix: "shortening warmup or creating valid
live-eligible proxies without touching the seal".

The substitution tested here is the obvious one. A trailing percentile of a level is
only needed if the level drifts. Replace it with fixed cut points on the raw level,
taken from TRAIN, and the warmup collapses to the 29 days the correlation window
itself needs. The cut points are TRAIN constants with exactly the epistemic standing
of Lineage-021's 0.60 volatility threshold: fitted once, on data already spent.

Three things must hold for the substitution to be honest, and all three are measured
here rather than assumed:

  1. AGREEMENT   the two rules must pick the same state on most days
  2. ECONOMICS   the engine must produce materially the same result on the common window
  3. BLINDNESS   cut points fitted on 2020-2022 alone must agree with full-sample cut
                 points, otherwise the "constant" is really a full-sample fit

Reads only the TRAIN cache. No sealed split, no credentials, no network.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import claude_l021_independent_replay as rep  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "artifacts" / "results" / "m03_live_eligible_state_rule.json"

LOOKBACK = 14
HOLD_BUDGET_DIVISOR = 5
TERCILE_QUANTILES = (1.0 / 3.0, 2.0 / 3.0)
STATE_HOLD_ARMS = {"low": 0, "mid": 10, "high": 3}
BLIND_FIT_END = np.datetime64("2023-01-01")
WALK_FORWARD_SPLIT = BLIND_FIT_END
WINDOW_LADDER = [21, 42, 63, 126, 189, 252]

# Warmup of every other causal input, so the binding constraint is identified rather
# than assumed: momentum 14, market volatility 28, liquidity bound 20, causal slice
# volume 20, correlation window 28 plus one day of lag.
OTHER_WARMUPS = {"momentum_lookback": 14, "market_volatility_28d": 28,
                 "liquidity_bound_20d": 20, "causal_slice_volume_20d": 20,
                 "correlation_window_28d_plus_lag": 29}


def state_of(series: np.ndarray, cuts: tuple[float, float]) -> np.ndarray:
    """0 low, 1 mid, 2 high, -1 undefined. Same comparison the engine performs."""
    lo, hi = cuts
    out = np.full(series.shape[0], -1, dtype=np.int8)
    ok = np.isfinite(series)
    out[ok & (series < lo)] = 0
    out[ok & (series >= lo) & (series < hi)] = 1
    out[ok & (series >= hi)] = 2
    return out


def metrics_on(pnl: np.ndarray, capital: float) -> dict:
    years = len(pnl) / rep.ANNUALIZATION_DAYS
    total = float(pnl.sum())
    equity = np.cumsum(pnl)
    peak = np.maximum.accumulate(np.concatenate([[0.0], equity]))[1:]
    dd = float(np.max(peak - equity)) / capital if len(equity) else 0.0
    sd = float(np.std(pnl, ddof=1)) if len(pnl) > 1 else 0.0
    pos = float(pnl[pnl > 0].sum())
    neg = float(-pnl[pnl < 0].sum())
    return {"total_pnl": total,
            "annualized_return": total / capital / years if years > 0 else 0.0,
            "daily_sharpe": float(np.mean(pnl) / sd * np.sqrt(rep.ANNUALIZATION_DAYS)) if sd > 0 else 0.0,
            "daily_profit_factor": pos / neg if neg > 0 else float("inf"),
            "max_drawdown_fraction": dd, "scored_days": int(len(pnl))}


def window_sharpe(pnl: np.ndarray, dates: np.ndarray) -> dict:
    early = dates < WALK_FORWARD_SPLIT
    out = {}
    for label, mask in (("in_2020_22", early), ("out_2023_24", ~early)):
        seg = pnl[mask]
        sd = float(np.std(seg, ddof=1)) if len(seg) > 1 else 0.0
        out[label] = float(np.mean(seg) / sd * np.sqrt(rep.ANNUALIZATION_DAYS)) if sd > 0 else 0.0
    return out


def replay(panel, state_series, cuts, sc):
    return rep.run(panel, sc, lookback_days=LOOKBACK, hold_days=HOLD_BUDGET_DIVISOR,
                   causal_volume=True,
                   state_hold={"terciles": list(cuts), **STATE_HOLD_ARMS},
                   idio_rank_cache=state_series)


def main() -> None:
    panel = rep.load_panel()
    dates_all = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    raw = rep.idio_dispersion_raw(panel)
    rank = rep.idio_share_rank(panel)

    finite_raw = np.isfinite(raw)
    first_raw_day = int(np.argmax(finite_raw))
    first_rank_day = int(np.argmax(np.isfinite(rank)))

    # --- cut points -------------------------------------------------------------
    full_cuts = tuple(float(np.quantile(raw[finite_raw], q)) for q in TERCILE_QUANTILES)
    blind_mask = finite_raw & (dates_all < BLIND_FIT_END)
    blind_cuts = tuple(float(np.quantile(raw[blind_mask], q)) for q in TERCILE_QUANTILES)

    print(f"raw dispersion available from day {first_raw_day} ({dates_all[first_raw_day]}), "
          f"percentile rank only from day {first_rank_day} ({dates_all[first_rank_day]})")
    print(f"full-sample cut points  low<{full_cuts[0]:.4f}  high>={full_cuts[1]:.4f}")
    print(f"blind 2020-22 cut points low<{blind_cuts[0]:.4f}  high>={blind_cuts[1]:.4f}")

    # --- 1. agreement -----------------------------------------------------------
    s_rank = state_of(rank, TERCILE_QUANTILES)
    s_full = state_of(raw, full_cuts)
    s_blind = state_of(raw, blind_cuts)
    both = (s_rank >= 0) & (s_full >= 0)
    confusion = [[int(((s_rank == a) & (s_full == b) & both).sum()) for b in (0, 1, 2)]
                 for a in (0, 1, 2)]
    agreement = {
        "comparable_days": int(both.sum()),
        "exact_state_agreement": float((s_rank[both] == s_full[both]).mean()),
        "flat_decision_agreement": float(((s_rank[both] == 0) == (s_full[both] == 0)).mean()),
        "adjacent_or_exact": float((np.abs(s_rank[both] - s_full[both]) <= 1).mean()),
        "opposite_extreme_days": int((np.abs(s_rank[both] - s_full[both]) == 2).sum()),
        "confusion_rank_rows_absolute_cols": confusion,
        "blind_vs_full_cut_state_agreement": float(
            (s_blind[(s_blind >= 0) & (s_full >= 0)] == s_full[(s_blind >= 0) & (s_full >= 0)]).mean()),
    }
    print("\nagreement: exact {exact_state_agreement:.3f}  flat-decision {flat_decision_agreement:.3f} "
          " opposite-extreme days {opposite_extreme_days}".format(**agreement))
    print(f"blind vs full cut points agree on {agreement['blind_vs_full_cut_state_agreement']:.3f} of days")

    # --- 2. economics on the COMMON window --------------------------------------
    variants = {
        "PERCENTILE_L028": (rank, TERCILE_QUANTILES),
        "ABSOLUTE_FULL_SAMPLE_CUTS": (raw, full_cuts),
        "ABSOLUTE_BLIND_2020_22_CUTS": (raw, blind_cuts),
    }
    runs = {}
    for name, (series, cuts) in variants.items():
        r = replay(panel, series, cuts, rep.Scenario("BASELINE_100K"))
        runs[name] = r
        print(f"\n{name}: own-window ann {r['annualized_return']*100:.2f}% "
              f"sharpe {r['daily_sharpe']:.3f} dd {r['max_drawdown_fraction']*100:.2f}% "
              f"scored {r['scored_days']}d holds {r['state_hold_counts']}")

    common_start = max(int(r["_days"][0]) for r in runs.values())
    report = {}
    for name, r in runs.items():
        keep = r["_days"] >= common_start
        pnl = r["_daily_pnl"][keep]
        d = r["_days"][keep].astype("datetime64[ms]").astype("datetime64[D]")
        m = metrics_on(pnl, r["capital"])
        m["walk_forward_sharpe"] = window_sharpe(pnl, d)
        m["state_hold_counts_full_run"] = r["state_hold_counts"]
        m["own_window_scored_days"] = r["scored_days"]
        m["own_window_annualized_return"] = r["annualized_return"]
        report[name] = m
        print(f"common-window {name:28s} ann {m['annualized_return']*100:6.2f}% "
              f"sharpe {m['daily_sharpe']:5.3f} pf {m['daily_profit_factor']:5.3f} "
              f"dd {m['max_drawdown_fraction']*100:5.2f}% "
              f"wf {m['walk_forward_sharpe']['in_2020_22']:.3f}/{m['walk_forward_sharpe']['out_2023_24']:.3f}")

    # --- 3. warmup accounting ---------------------------------------------------
    warmup = {
        "percentile_rule_days": first_rank_day - first_raw_day + OTHER_WARMUPS["correlation_window_28d_plus_lag"],
        "percentile_rule_first_decision_day_index": first_rank_day,
        "absolute_rule_first_decision_day_index": first_raw_day,
        "absolute_rule_binding_warmup_days": max(OTHER_WARMUPS.values()),
        "binding_input": max(OTHER_WARMUPS, key=OTHER_WARMUPS.get),
        "other_input_warmups": OTHER_WARMUPS,
    }
    print(f"\nwarmup: percentile rule needs {warmup['percentile_rule_days']} days, "
          f"absolute rule needs {warmup['absolute_rule_binding_warmup_days']} "
          f"(binding input: {warmup['binding_input']})")

    # --- 4. the question the absolute rule was a proxy for ----------------------
    # If the level drifts, the percentile transform is load-bearing and cannot be
    # replaced by a constant. But its 252-day window is itself an inherited number
    # that has never been examined. A shorter window adapts faster and shortens
    # warmup proportionally. Acceptance is declared here before the sweep runs: take
    # the SHORTEST window that keeps baseline Sharpe and BOTH walk-forward Sharpes
    # within 5% of the frozen 252-day rule. This is a sensitivity sweep on one
    # inherited parameter for an operational purpose, not a search for the best one,
    # so the whole curve is reported and the shortest passing point is taken rather
    # than the highest scoring one.
    ref = report["PERCENTILE_L028"]
    tol = 0.95
    thresholds = {"daily_sharpe": tol * ref["daily_sharpe"],
                  "in_2020_22": tol * ref["walk_forward_sharpe"]["in_2020_22"],
                  "out_2023_24": tol * ref["walk_forward_sharpe"]["out_2023_24"]}
    print(f"\nwindow sweep acceptance (declared before running): sharpe >= {thresholds['daily_sharpe']:.3f}, "
          f"wf early >= {thresholds['in_2020_22']:.3f}, wf late >= {thresholds['out_2023_24']:.3f}")

    sweep = {}
    for w in WINDOW_LADDER:
        series = rep.idio_share_rank(panel, window=w)
        r = replay(panel, series, TERCILE_QUANTILES, rep.Scenario("BASELINE_100K"))
        keep = r["_days"] >= common_start
        pnl = r["_daily_pnl"][keep]
        d = r["_days"][keep].astype("datetime64[ms]").astype("datetime64[D]")
        m = metrics_on(pnl, r["capital"])
        m["walk_forward_sharpe"] = window_sharpe(pnl, d)
        m["state_hold_counts"] = r["state_hold_counts"]
        m["warmup_days"] = w + OTHER_WARMUPS["correlation_window_28d_plus_lag"]
        m["passes_declared_tolerance"] = bool(
            m["daily_sharpe"] >= thresholds["daily_sharpe"]
            and m["walk_forward_sharpe"]["in_2020_22"] >= thresholds["in_2020_22"]
            and m["walk_forward_sharpe"]["out_2023_24"] >= thresholds["out_2023_24"])
        sweep[str(w)] = m
        print(f"  window {w:3d}d (warmup {m['warmup_days']:3d}d)  ann {m['annualized_return']*100:6.2f}%  "
              f"sharpe {m['daily_sharpe']:5.3f}  dd {m['max_drawdown_fraction']*100:5.2f}%  "
              f"wf {m['walk_forward_sharpe']['in_2020_22']:.3f}/{m['walk_forward_sharpe']['out_2023_24']:.3f}  "
              f"{'PASS' if m['passes_declared_tolerance'] else 'fail'}")

    passing = [w for w in WINDOW_LADDER if sweep[str(w)]["passes_declared_tolerance"]]
    shortest = min(passing) if passing else None
    if shortest is None:
        print("\nno shorter window survives the declared tolerance; the 252-day window stands")
    else:
        print(f"\nshortest acceptable window {shortest}d -> warmup "
              f"{sweep[str(shortest)]['warmup_days']}d instead of {first_rank_day - first_raw_day + 29}d")

    payload = {
        "question": "can the standing candidate be operated live without the 281-day percentile warmup",
        "cache_sha256": panel["cache_sha256"],
        "acceptance_declared_before_measurement": [
            "state agreement must be high and disagreements must not be between opposite extremes",
            "common-window economics must be materially the same, not merely directionally similar",
            "cut points fitted blind on 2020-2022 must agree with full-sample cut points, "
            "otherwise the constant is a full-sample fit in disguise",
        ],
        "cut_points": {"full_sample": full_cuts, "blind_2020_22": blind_cuts,
                       "definition": "terciles of 1 minus mean pairwise 28-day return correlation"},
        "agreement": agreement,
        "economics_common_window": report,
        "percentile_window_sweep": {
            "purpose": "the shortest trailing window that preserves the economics, which sets the "
                       "minimum post-seal history before the candidate can be operated",
            "ladder": WINDOW_LADDER,
            "tolerance": "within 5% of the frozen 252-day rule on baseline Sharpe and on BOTH "
                         "walk-forward window Sharpes, declared before the sweep ran",
            "thresholds": thresholds,
            "rows": sweep,
            "shortest_acceptable_window_days": shortest,
            "resulting_warmup_days": sweep[str(shortest)]["warmup_days"] if shortest else None,
        },
        "warmup": warmup,
        "sealed_data_touched": "none. TRAIN cache only.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
