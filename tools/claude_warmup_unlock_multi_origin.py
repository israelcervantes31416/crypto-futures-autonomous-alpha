"""The hybrid-reference warmup test, redone with multiple origins instead of one.

The first version of this test evaluated on 2023-2024 only, and reported that every
variant -- including a pure fixed reference at a 29-day warmup -- beat the frozen 252-day
rule by 18 to 24 percent. That result is CONTAMINATED and is not used.

Why: the previous round already measured that fixed TRAIN cut points give walk-forward
Sharpe 0.918 early and 1.999 late against the percentile rule's 1.419 and 1.720. They lose
badly in the early window and win in the late one. Choosing 2023-2024 as the evaluation
window was therefore not blind -- I already knew which window favours the treatment. An
acceptance rule declared before the sweep is worthless when the WINDOW was chosen with
knowledge of the answer, and a single-window test cannot establish robustness at all.

This version uses a rolling origin. For each origin date the reference pool is everything
strictly before it, an eighteen-month gap is left unbridged to reproduce the live situation
(2025 consumed, 2026H1 sealed), and the evaluation window is the year following the gap.
Four origins give four independent evaluation windows, and a rule that only works in one of
them is exposed rather than promoted.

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
from claude_warmup_unlock import STATE_HOLD, hybrid_rank, metrics, run, state_of  # noqa: E402

OUT = REPO / "artifacts" / "results" / "m03_warmup_unlock_multi_origin.json"

# Rolling origins. Pool is everything before the origin; the evaluation window starts after
# a gap and runs one year. Declared here, and every origin is reported regardless of result.
ORIGINS = ["2021-07-01", "2022-01-01", "2022-07-01", "2023-01-01"]
GAP_DAYS = 180          # a shorter gap than live, because the panel is only five years long
EVAL_DAYS = 365
RECENT_LADDER = [0, 63, 189]
TOLERANCE = 0.90


def main() -> None:
    panel = rep.load_panel()
    raw = rep.idio_dispersion_raw(panel)
    truth = rep.idio_share_rank(panel, window=252)
    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = raw.shape[0]
    s_true = frozen_state = state_of(truth)

    frozen_run = run(panel, truth)
    print(f"gap {GAP_DAYS}d, evaluation {EVAL_DAYS}d per origin, "
          f"{len(ORIGINS)} origins x {len(RECENT_LADDER)} values of k\n")

    per_origin = {}
    for origin in ORIGINS:
        o = np.datetime64(origin)
        pool_mask = dates < o
        eval_from = int(np.searchsorted(dates, o)) + GAP_DAYS
        eval_to = min(eval_from + EVAL_DAYS, n)
        if eval_to - eval_from < 200 or int((pool_mask & np.isfinite(raw)).sum()) < 300:
            print(f"origin {origin}: insufficient pool or evaluation window, skipped")
            continue
        start_ms = int(panel["day_ms"][eval_from])
        end_ms = int(panel["day_ms"][eval_to - 1])

        def window_metrics(r):
            d = r["_days"]
            keep = (d >= start_ms) & (d <= end_ms)
            return metrics(r["_daily_pnl"][keep], r["capital"]) if keep.any() else None

        base = window_metrics(frozen_run)
        row = {"pool_days": int((pool_mask & np.isfinite(raw)).sum()),
               "eval_from": str(dates[eval_from]), "eval_to": str(dates[eval_to - 1]),
               "frozen": base, "variants": {}}
        print(f"origin {origin}  pool {row['pool_days']}d  eval {row['eval_from']}..{row['eval_to']}")
        print(f"  frozen 252d: ann {base['annualized_return']*100:6.2f}%  "
              f"sharpe {base['daily_sharpe']:5.3f}  dd {base['max_drawdown_fraction']*100:5.2f}%")

        for k in RECENT_LADDER:
            hyb = hybrid_rank(raw, dates, pool_mask, eval_from, k)
            s_hyb = state_of(hyb)
            both = (s_true >= 0) & (s_hyb >= 0)
            both[:eval_from] = False
            both[eval_to:] = False
            agree = float((s_true[both] == s_hyb[both]).mean()) if both.any() else float("nan")
            m = window_metrics(run(panel, hyb))
            ret_r = (m["annualized_return"] / base["annualized_return"]
                     if base["annualized_return"] else float("nan"))
            shp_r = (m["daily_sharpe"] / base["daily_sharpe"]
                     if base["daily_sharpe"] else float("nan"))
            row["variants"][str(k)] = {
                "recent_days": k, "live_warmup_days": (k + 29) if k > 0 else 29,
                "exact_state_agreement": agree, **m,
                "return_retention": ret_r, "sharpe_retention": shp_r,
                "passes_tolerance": bool(ret_r >= TOLERANCE and shp_r >= TOLERANCE)}
            print(f"    k={k:3d} agree {agree:.3f}  ann {m['annualized_return']*100:6.2f}%  "
                  f"sharpe {m['daily_sharpe']:5.3f}  retention {ret_r*100:6.1f}% / {shp_r*100:6.1f}%  "
                  f"{'PASS' if row['variants'][str(k)]['passes_tolerance'] else 'fail'}")
        per_origin[origin] = row
        print()

    # A variant is only usable if it clears the tolerance in EVERY origin. One win out of
    # four is what a non-robust rule looks like and it must not read as a pass.
    summary = {}
    for k in RECENT_LADDER:
        passes = [per_origin[o]["variants"][str(k)]["passes_tolerance"] for o in per_origin]
        rets = [per_origin[o]["variants"][str(k)]["return_retention"] for o in per_origin]
        shps = [per_origin[o]["variants"][str(k)]["sharpe_retention"] for o in per_origin]
        agr = [per_origin[o]["variants"][str(k)]["exact_state_agreement"] for o in per_origin]
        summary[str(k)] = {
            "origins_passed": int(sum(passes)), "origins_total": len(passes),
            "robust_across_all_origins": bool(all(passes)),
            "return_retention_min": float(np.min(rets)), "return_retention_mean": float(np.mean(rets)),
            "sharpe_retention_min": float(np.min(shps)), "sharpe_retention_mean": float(np.mean(shps)),
            "state_agreement_mean": float(np.mean(agr)),
            "live_warmup_days": (k + 29) if k > 0 else 29}
    robust = [k for k in RECENT_LADDER if summary[str(k)]["robust_across_all_origins"]]

    print("summary across origins (a variant must clear the tolerance in EVERY origin):")
    for k in RECENT_LADDER:
        s = summary[str(k)]
        print(f"  k={k:3d} warmup {s['live_warmup_days']:3d}d  passed {s['origins_passed']}/"
              f"{s['origins_total']}  retention min {s['return_retention_min']*100:6.1f}% "
              f"mean {s['return_retention_mean']*100:6.1f}%  sharpe min "
              f"{s['sharpe_retention_min']*100:6.1f}%  agree {s['state_agreement_mean']:.3f}")
    print(f"\nrobust across all origins: {robust if robust else 'NONE'}")

    payload = {
        "question": "does a hybrid reference distribution let the champion operate sooner, "
                    "robustly across evaluation origins",
        "why_the_single_origin_version_is_not_used": (
            "it evaluated on 2023-2024 only and reported every variant beating the frozen rule by "
            "18-24%. But the prior round had already measured fixed TRAIN cut points at walk-forward "
            "Sharpe 0.918 early and 1.999 late against 1.419 and 1.720 -- they lose badly early and "
            "win late. Choosing 2023-2024 was therefore not blind. An acceptance rule declared "
            "before a sweep is worthless when the evaluation WINDOW was chosen knowing which window "
            "favours the treatment, and one window cannot establish robustness."),
        "design": {"origins": ORIGINS, "gap_days": GAP_DAYS, "eval_days": EVAL_DAYS,
                   "recent_ladder": RECENT_LADDER, "tolerance": TOLERANCE,
                   "rule": "a variant is usable only if it clears the tolerance in EVERY origin"},
        "per_origin": per_origin,
        "summary": summary,
        "robust_variants": robust,
        "sealed_status": "nothing sealed was read; 2025 and 2026H1 untouched",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
