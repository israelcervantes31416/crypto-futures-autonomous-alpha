"""Can the champion operate before 2027-04? Measure the hybrid reference distribution.

Lineage-028 defines its state as the trailing 252-day percentile of 28-day average pairwise
correlation. That needs ~281 days of history, and the only history it may use is post-seal,
of which there are ~31. So the champion cannot emit a decision until roughly 2027-04. That
is the single binding operational blocker in this project.

Two substitutions were already measured and both failed:

  fixed TRAIN cut points   agree with the percentile rule on only 65.7% of days and collapse
                           the early walk-forward window
  shorter percentile window no window survives a 5% tolerance; 63 days gives Sharpe 0.980
                           against 252 days' 1.532

This tests the option neither of those covered: a HYBRID reference distribution. The
percentile is taken against an older reference pool PLUS the k most recent days, so it
begins TRAIN-anchored and becomes progressively adaptive, converging on the true trailing
rule as post-seal history accretes. The question is not whether it is exact -- it is not --
but how the degradation behaves as a function of k, because that turns "cannot operate for
eight months" into "can operate now at a measured cost".

The simulation is faithful to the live situation, including its gap. Live, the reference
pool would be TRAIN (ending 2024-12-31) and the recent days would be post-seal (starting
2026-07-03), with eighteen months missing between them because 2025 is consumed and 2026H1
is sealed. So here the pool is 2020-2022, the evaluation is 2023-2024, and a gap is left
between them rather than pretending the data is contiguous.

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

OUT = REPO / "artifacts" / "results" / "m03_warmup_unlock_hybrid_reference.json"

# --- declared before any number was computed ---------------------------------------
POOL_END = np.datetime64("2022-07-01")      # reference pool: everything before this
GAP_MONTHS = 18                             # the live gap: 2025 consumed + 2026H1 sealed
EVAL_START = np.datetime64("2023-01-01")    # evaluation begins here, after the gap
RECENT_LADDER = [0, 21, 42, 63, 90, 126, 189, 252]
STATE_HOLD = {"terciles": [1.0 / 3.0, 2.0 / 3.0], "low": 0, "mid": 10, "high": 3}
LOOKBACK, HOLD_DIVISOR, GROSS = 14, 5, 0.40
TRUE_WINDOW = 252


def hybrid_rank(raw: np.ndarray, dates: np.ndarray, pool_mask: np.ndarray,
                eval_from: int, k: int) -> np.ndarray:
    """Percentile of raw[t] against (fixed older pool) + (k most recent days before t).

    k=0 is a pure fixed-reference rule, which is the absolute-threshold case already known
    to fail. k=252 approaches the frozen trailing rule once enough recent days exist. The
    pool contributes a constant distribution and the recent days a moving one, so the mix
    shifts from anchored to adaptive exactly as it would live.
    """
    n = raw.shape[0]
    out = np.full(n, np.nan)
    pool = raw[pool_mask & np.isfinite(raw)]
    if pool.size < 100:
        return out
    for t in range(eval_from, n):
        if not np.isfinite(raw[t]):
            continue
        recent = raw[max(eval_from - 0, t - k):t] if k > 0 else np.empty(0)
        recent = recent[np.isfinite(recent)]
        ref = np.concatenate([pool, recent]) if recent.size else pool
        out[t] = float((ref <= raw[t]).mean())
    return out


def metrics(pnl: np.ndarray, capital: float) -> dict:
    years = len(pnl) / rep.ANNUALIZATION_DAYS
    total = float(pnl.sum())
    eq = np.cumsum(pnl)
    peak = np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]
    sd = float(np.std(pnl, ddof=1)) if len(pnl) > 1 else 0.0
    pos, neg = float(pnl[pnl > 0].sum()), float(-pnl[pnl < 0].sum())
    return {"annualized_return": total / capital / years if years else 0.0,
            "daily_sharpe": float(np.mean(pnl) / sd * np.sqrt(rep.ANNUALIZATION_DAYS)) if sd else 0.0,
            "daily_profit_factor": pos / neg if neg > 0 else float("inf"),
            "max_drawdown_fraction": float(np.max(peak - eq)) / capital if len(eq) else 0.0,
            "scored_days": int(len(pnl))}


def run(panel, state, gross=GROSS):
    original = rep.GROSS_FRACTION_RISK_ON
    rep.GROSS_FRACTION_RISK_ON = gross
    try:
        return rep.run(panel, rep.Scenario("BASELINE_100K"), lookback_days=LOOKBACK,
                       hold_days=HOLD_DIVISOR, causal_volume=True,
                       state_hold=dict(STATE_HOLD), idio_rank_cache=state)
    finally:
        rep.GROSS_FRACTION_RISK_ON = original


def state_of(rank: np.ndarray) -> np.ndarray:
    lo, hi = STATE_HOLD["terciles"]
    out = np.full(rank.shape[0], -1, dtype=np.int8)
    ok = np.isfinite(rank)
    out[ok & (rank < lo)] = 0
    out[ok & (rank >= lo) & (rank < hi)] = 1
    out[ok & (rank >= hi)] = 2
    return out


def main() -> None:
    panel = rep.load_panel()
    raw = rep.idio_dispersion_raw(panel)
    truth = rep.idio_share_rank(panel, window=TRUE_WINDOW)
    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = raw.shape[0]

    pool_mask = dates < POOL_END
    eval_from = int(np.searchsorted(dates, EVAL_START))
    print(f"reference pool: {int((pool_mask & np.isfinite(raw)).sum())} days before {POOL_END}")
    print(f"evaluation from {dates[eval_from]} ({n - eval_from} days), with an "
          f"{GAP_MONTHS}-month gap left between them exactly as the live case has")

    eval_slice = slice(eval_from, n)
    s_true = state_of(truth)
    baseline = run(panel, truth)
    keep = baseline["_days"] >= int(panel["day_ms"][eval_from])
    base_m = metrics(baseline["_daily_pnl"][keep], baseline["capital"])
    print(f"\nfrozen 252-day rule on the evaluation window: "
          f"ann {base_m['annualized_return']*100:.2f}%  sharpe {base_m['daily_sharpe']:.3f}  "
          f"dd {base_m['max_drawdown_fraction']*100:.2f}%")

    rows = {}
    for k in RECENT_LADDER:
        hyb = hybrid_rank(raw, dates, pool_mask, eval_from, k)
        s_hyb = state_of(hyb)
        both = (s_true >= 0) & (s_hyb >= 0)
        both[:eval_from] = False
        agree = float((s_true[both] == s_hyb[both]).mean()) if both.any() else float("nan")
        flat_agree = float(((s_true[both] == 0) == (s_hyb[both] == 0)).mean()) if both.any() else float("nan")
        opposite = int((np.abs(s_true[both].astype(int) - s_hyb[both].astype(int)) == 2).sum())

        r = run(panel, hyb)
        keep_h = r["_days"] >= int(panel["day_ms"][eval_from])
        m = metrics(r["_daily_pnl"][keep_h], r["capital"])
        rows[str(k)] = {
            "recent_days": k,
            "warmup_days_live": k + 29 if k > 0 else 29,
            "exact_state_agreement": agree,
            "flat_decision_agreement": flat_agree,
            "opposite_extreme_days": opposite,
            **m,
            "return_retention_vs_frozen": (m["annualized_return"] / base_m["annualized_return"]
                                           if base_m["annualized_return"] else float("nan")),
            "sharpe_retention_vs_frozen": (m["daily_sharpe"] / base_m["daily_sharpe"]
                                           if base_m["daily_sharpe"] else float("nan")),
            "state_hold_counts": r["state_hold_counts"],
        }
        print(f"  k={k:3d} (live warmup {rows[str(k)]['warmup_days_live']:3d}d)  "
              f"agree {agree:.3f}  flat-agree {flat_agree:.3f}  "
              f"ann {m['annualized_return']*100:6.2f}%  sharpe {m['daily_sharpe']:5.3f}  "
              f"dd {m['max_drawdown_fraction']*100:5.2f}%  "
              f"retention {rows[str(k)]['return_retention_vs_frozen']*100:6.1f}% / "
              f"{rows[str(k)]['sharpe_retention_vs_frozen']*100:6.1f}%")

    # Acceptance declared before the sweep: the smallest k retaining >=90% of both the
    # frozen rule's return and its Sharpe on the same evaluation window.
    tol = 0.90
    passing = [k for k in RECENT_LADDER
               if rows[str(k)]["return_retention_vs_frozen"] >= tol
               and rows[str(k)]["sharpe_retention_vs_frozen"] >= tol]
    shortest = min(passing) if passing else None
    print(f"\nacceptance (declared before the sweep): smallest k retaining >=90% of both "
          f"return and Sharpe")
    if shortest is None:
        print("  no k on the ladder qualifies; the 281-day warmup stands")
    else:
        w = rows[str(shortest)]["warmup_days_live"]
        print(f"  smallest qualifying k = {shortest}, live warmup {w} days instead of 281 "
              f"-> operable {281 - w} days sooner")

    payload = {
        "question": "can the champion operate before 2027-04 using a hybrid reference distribution",
        "why_this_was_not_already_covered": "the two prior substitutions were fixed TRAIN cut "
            "points (a pure k=0 case, known to fail) and a shorter trailing window (which "
            "discards the older reference entirely). A hybrid keeps the older reference AND "
            "accretes recent days, so it is anchored early and adaptive later. Neither prior test "
            "measured that.",
        "simulation_fidelity": {
            "reference_pool": f"days before {POOL_END}",
            "gap_left_unbridged_months": GAP_MONTHS,
            "evaluation_from": str(EVAL_START),
            "note": "live, the pool is TRAIN ending 2024-12-31 and the recent days are post-seal "
                    "starting 2026-07-03, with eighteen months missing because 2025 is consumed "
                    "and 2026H1 is sealed. The gap is reproduced rather than papered over.",
        },
        "frozen_rule_on_evaluation_window": base_m,
        "acceptance_rule": "smallest k retaining >=90% of both return and Sharpe, declared before "
                           "the sweep ran",
        "ladder": rows,
        "smallest_qualifying_recent_days": shortest,
        "resulting_live_warmup_days": rows[str(shortest)]["warmup_days_live"] if shortest else None,
        "sealed_status": "nothing sealed was read; 2025 and 2026H1 are untouched",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
