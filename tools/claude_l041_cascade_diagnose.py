"""Lineage-041 diagnostic: is the reversion a mechanism or is it five monster bounces?

Stage 1 reported a mean two-hour return of about +2 percent after an eight-sigma four-bar
crash. A mean over a violently skewed distribution is exactly the statistic that a handful
of events can manufacture, and this project has already retracted one claim built on a mean
that a percentile test refuted. So before any model is fitted, the same number is attacked
from the directions that would break it:

  MEDIAN vs MEAN     if the median is flat and the mean is +2 percent, the mechanism is a
                     lottery ticket and the sizing rule has to be told so.
  SYMBOL SHARE       one name -- LUNAUSDT traded through the Terra collapse and is in this
                     panel -- could carry the whole number.
  MONTH SHARE        May 2021 and May 2022 were market-wide cascades. If the result lives
                     there it is one macro event repeated across correlated symbols, not
                     1,336 independent observations.
  CLUSTERED N        events are counted per symbol but arrive together. The number of
                     distinct DAYS is the honest sample size, not the number of events.
  TRIMMED MEAN       drop the best 1 and 5 percent of outcomes. A mechanism survives that;
                     a jackpot does not.
  DELISTING TRAP     a crash-to-zero name is where a contrarian dies. Worst outcomes are
                     listed by name.

Reads only TRAIN. No network, no credentials.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
from claude_l041_cascade_events import (  # noqa: E402
    BARS_PER_DAY, MAX_HORIZON, daily_eligibility, detect_events, event_paths,
    excursions, first_passage, load_flat_panel,
)

OUT = REPO / "artifacts" / "results" / "m09_lineage_041_cascade_diagnostic.json"

# The cells attacked here are the head of the stage-1 ranking plus one deliberately
# larger-sample cell, so the diagnostic is not run only on the most flattering row.
CELLS = [
    {"k": 4, "z": 8.0, "polarity": "CRASH", "target": 1.0, "stop": 1.0, "horizon": 8},
    {"k": 4, "z": 8.0, "polarity": "CRASH", "target": 0.5, "stop": 1.0, "horizon": 8},
    {"k": 4, "z": 6.0, "polarity": "CRASH", "target": 0.5, "stop": 1.0, "horizon": 8},
    {"k": 1, "z": 6.0, "polarity": "CRASH", "target": 0.5, "stop": 0.5, "horizon": 8},
    {"k": 4, "z": 4.0, "polarity": "CRASH", "target": 0.5, "stop": 1.0, "horizon": 8},
]


def outcomes(flat, elig, cell) -> dict:
    events = detect_events(flat, elig, cell["k"], cell["z"])
    mask = events["dislocation"] < 0 if cell["polarity"] == "CRASH" else events["dislocation"] > 0
    sub = {key: (v[mask] if isinstance(v, np.ndarray) else v)
           for key, v in events.items() if key != "n"}
    sub["n"] = int(mask.sum())
    paths = event_paths(flat, sub)
    entry = sub["entry_price"]
    d = np.abs(sub["dislocation"])
    side = 1 if cell["polarity"] == "CRASH" else -1
    target, stop, horizon = cell["target"], cell["stop"], cell["horizon"]
    if side > 0:
        up, dn = entry * (1.0 + target * d), entry * (1.0 - stop * d)
    else:
        up, dn = entry * (1.0 + stop * d), entry * (1.0 - target * d)
    fp = first_passage(paths, entry, up, dn, horizon)
    label = fp["label"]
    hit_t = label == (1 if side > 0 else -1)
    hit_s = label == (-1 if side > 0 else 1)
    timeout = label == 0
    gross = np.where(hit_t, target * d, np.where(hit_s, -stop * d, 0.0))
    gross = np.where(timeout, side * fp["timeout_return"], gross)
    ok = np.isfinite(gross)
    stamps = flat["bar_ms"][sub["bar"]].astype("datetime64[ms]").astype("datetime64[D]")
    exc = excursions(paths, entry, horizon)
    return {
        "gross": gross[ok],
        "symbol": np.array([flat["symbols"][j] for j in sub["symbol"]])[ok],
        "date": stamps[ok],
        "dislocation": d[ok],
        "jump_z": sub["jump_z"][ok],
        "mfe": (exc["max_up"] if side > 0 else -exc["max_dn"])[ok],
        "mae": (exc["max_dn"] if side > 0 else -exc["max_up"])[ok],
    }


def attack(res: dict) -> dict:
    g = res["gross"]
    n = g.size
    months = np.array([str(d)[:7] for d in res["date"]])
    days = np.array([str(d) for d in res["date"]])
    pos = g[g > 0]
    total_pos = float(pos.sum()) if pos.size else 0.0

    sym_share = {}
    for symbol in set(res["symbol"].tolist()):
        m = res["symbol"] == symbol
        sym_share[symbol] = float(g[m][g[m] > 0].sum() / total_pos) if total_pos > 0 else 0.0
    month_share = {}
    for month in set(months.tolist()):
        m = months == month
        month_share[month] = float(g[m][g[m] > 0].sum() / total_pos) if total_pos > 0 else 0.0

    top_sym = sorted(sym_share.items(), key=lambda kv: -kv[1])[:5]
    top_month = sorted(month_share.items(), key=lambda kv: -kv[1])[:5]

    order = np.argsort(g)
    def trimmed(frac: float) -> float:
        cut = max(1, int(round(frac * n)))
        return float(np.mean(g[order][:-cut]))

    # Leave-one-out over symbols: the worst case for the mean if one name is removed.
    loo = {}
    for symbol in set(res["symbol"].tolist()):
        m = res["symbol"] != symbol
        if m.sum() > 30:
            loo[symbol] = float(np.mean(g[m]))
    worst_loo = min(loo.items(), key=lambda kv: kv[1]) if loo else ("none", float("nan"))

    # Leave-one-out over calendar months, same idea for time concentration.
    loo_m = {}
    for month in set(months.tolist()):
        m = months != month
        if m.sum() > 30:
            loo_m[month] = float(np.mean(g[m]))
    worst_loo_m = min(loo_m.items(), key=lambda kv: kv[1]) if loo_m else ("none", float("nan"))

    worst_idx = order[:8]
    return {
        "n_events": n,
        "n_distinct_days": int(np.unique(days).size),
        "events_per_distinct_day": float(n / max(np.unique(days).size, 1)),
        "mean_pct": float(np.mean(g)) * 100.0,
        "median_pct": float(np.median(g)) * 100.0,
        "share_positive": float((g > 0).mean()),
        "mean_trimmed_top1pct": trimmed(0.01) * 100.0,
        "mean_trimmed_top5pct": trimmed(0.05) * 100.0,
        "std_pct": float(np.std(g)) * 100.0,
        "t_stat_naive_iid": float(np.mean(g) / (np.std(g, ddof=1) / np.sqrt(n))),
        "t_stat_clustered_by_day": float(
            np.mean(g) / (np.std(
                np.array([g[days == day].mean() for day in np.unique(days)]), ddof=1)
                / np.sqrt(np.unique(days).size))),
        "top_symbol_shares_of_gross_positive": dict(top_sym),
        "top_month_shares_of_gross_positive": dict(top_month),
        "worst_leave_one_symbol_out_mean_pct": {worst_loo[0]: worst_loo[1] * 100.0},
        "worst_leave_one_month_out_mean_pct": {worst_loo_m[0]: worst_loo_m[1] * 100.0},
        "mean_mfe_pct": float(np.nanmean(res["mfe"])) * 100.0,
        "mean_mae_pct": float(np.nanmean(res["mae"])) * 100.0,
        "worst_events": [
            {"symbol": str(res["symbol"][i]), "date": str(res["date"][i]),
             "jump_z": float(res["jump_z"][i]),
             "dislocation_pct": float(res["dislocation"][i]) * 100.0,
             "outcome_pct": float(g[i]) * 100.0}
            for i in worst_idx
        ],
        "by_year": {
            str(year): {
                "n": int((np.array([int(str(d)[:4]) for d in res["date"]]) == year).sum()),
                "mean_pct": float(np.mean(
                    g[np.array([int(str(d)[:4]) for d in res["date"]]) == year])) * 100.0,
            }
            for year in range(2020, 2025)
            if (np.array([int(str(d)[:4]) for d in res["date"]]) == year).sum() > 20
        },
    }


def main() -> None:
    flat = load_flat_panel()
    elig = daily_eligibility(flat)
    report = {}
    for cell in CELLS:
        tag = (f"K{cell['k']}_Z{cell['z']:g}_{cell['polarity']}_T{cell['target']:g}"
               f"_S{cell['stop']:g}_H{cell['horizon']}")
        res = outcomes(flat, elig, cell)
        a = attack(res)
        report[tag] = {"cell": cell, "attack": a}
        print(f"\n=== {tag} ===")
        print(f"  n={a['n_events']}  distinct days={a['n_distinct_days']}  "
              f"events/day={a['events_per_distinct_day']:.2f}")
        print(f"  mean {a['mean_pct']:+.3f}%   MEDIAN {a['median_pct']:+.3f}%   "
              f"share>0 {a['share_positive']:.3f}")
        print(f"  trimmed top1% {a['mean_trimmed_top1pct']:+.3f}%   "
              f"top5% {a['mean_trimmed_top5pct']:+.3f}%")
        print(f"  t naive-iid {a['t_stat_naive_iid']:+.2f}   "
              f"t CLUSTERED-by-day {a['t_stat_clustered_by_day']:+.2f}")
        print(f"  MFE {a['mean_mfe_pct']:+.2f}%  MAE {a['mean_mae_pct']:+.2f}%")
        print(f"  top symbols {a['top_symbol_shares_of_gross_positive']}")
        print(f"  top months  {a['top_month_shares_of_gross_positive']}")
        print(f"  worst leave-one-symbol-out {a['worst_leave_one_symbol_out_mean_pct']}")
        print(f"  worst leave-one-month-out  {a['worst_leave_one_month_out_mean_pct']}")
        print(f"  by year {json.dumps(a['by_year'], default=lambda x: round(float(x), 3))}")
        print(f"  worst events:")
        for w in a["worst_events"][:5]:
            print(f"    {w['symbol']:10s} {w['date']}  z={w['jump_z']:+7.2f}  "
                  f"d={w['dislocation_pct']:6.2f}%  outcome {w['outcome_pct']:+7.2f}%")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "lineage": "M09-LINEAGE-041-CASCADE-REVERSION",
        "stage": "1b_robustness_attack_on_the_unconditional_mean",
        "purpose": "the stage-1 headline is a mean over a violently skewed distribution. This "
                   "attacks it with the median, trimming, symbol and month concentration, "
                   "leave-one-out and a day-clustered t-statistic, before any model exists.",
        "cells": report,
    }, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
