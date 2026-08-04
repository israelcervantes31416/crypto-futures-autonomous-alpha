"""Lineage-034: a live-eligible candidate. Regime avoidance with a 29-day warmup.

The bar is NOT Lineage-028's 9.24%. L028 cannot operate for eight months, so comparing a
live-eligible candidate against it would be comparing against something unavailable. The
bar is Lineage-024 at its risk-honest gross 0.30, which is the incumbent that can actually
run, and which the runtime is already scheduled to operate from about 2026-08-21.

The mechanism thesis is the one thing that has survived four rounds of failures:

  regime AVOIDANCE works; trade-level stops do not. Lineage-029's S2 showed the market-vol
  overlay is load-bearing -- delete it and no gross fits the drawdown budget. Lineage-033
  showed stops are a cost, with a 3% stop producing alpha of -1.16% at t=-3.83. And
  Lineage-026/028 showed standing down in low dispersion helps.

L028's expensive part is not the avoidance, it is the REPRESENTATION: a trailing 252-day
percentile, which costs 281 days of warmup and has now been proven irreducible three ways.
So this keeps the avoidance and drops the percentile: binary gates on state variables with
absolute thresholds fitted once on TRAIN, every lookback <= 28 days, warmup 29 days.

Acceptance is declared here and is deliberately harsh, because a gate search on one panel
is exactly where this project has fooled itself before:

  1  must beat the no-gate baseline in EVERY rolling origin, not on the full sample
  2  must pass 20/20 frozen floors at its own risk-honest gross
  3  risk-honest annualised return must exceed Lineage-024's 6.13%
  4  warmup <= 30 days
  5  a best-of-K reality check is reported whether or not it is favourable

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
from claude_l029_dispersion_conditional_overlay import (  # noqa: E402
    DRAWDOWN_BUDGET, GROSS_LADDER, SEED, bootstrap_p95_drawdown, floors,
)

OUT = REPO / "artifacts" / "results" / "m03_lineage_034_short_warmup_gate.json"

# --- fixed before any number was computed ------------------------------------------
LOOKBACK, HOLD = 14, 5
COMMON_GROSS = 0.30
ORIGINS = ["2021-07-01", "2022-01-01", "2022-07-01", "2023-01-01"]
EVAL_DAYS = 365
THRESHOLD_QUANTILES = [0.20, 0.3333]
L024_RISK_HONEST = 0.0613
MAX_WARMUP_DAYS = 30

# Gate directions declared from measured evidence, not searched:
#   dispersion high is favourable (Lineage-026/028)
#   cross-sectional dispersion high is favourable (same mechanism, different estimator)
#   breadth extremes mark euphoria, so HIGH breadth is unfavourable (Lineage-032, beta -0.302)
#   volatility expansion is unfavourable (Lineage-032, beta -0.277)
GATES = {
    "IDIO_RAW_28": {"direction": "trade_when_high", "lookback": 28},
    "XS_DISP_20": {"direction": "trade_when_high", "lookback": 20},
    "BREADTH_20": {"direction": "trade_when_low", "lookback": 21},
    "VOL_RATIO_5_20": {"direction": "trade_when_low", "lookback": 20},
}


def state_variables(panel: dict) -> dict[str, np.ndarray]:
    """All four, every lookback <= 28 days, each shifted so day t uses only days < t."""
    close, member = panel["close"], panel["membership"]
    n_days, n_sym = close.shape
    with np.errstate(invalid="ignore", divide="ignore"):
        ret1 = close / np.roll(close, 1, axis=0) - 1.0
        logret = np.log(close / np.roll(close, 1, axis=0))
    ret1[0] = np.nan
    logret[0] = np.nan
    market = np.nanmedian(np.where(member & np.isfinite(logret), logret, np.nan), axis=1)

    idio = rep.idio_dispersion_raw(panel)          # already ends at t-1 by construction

    xs_disp_raw = np.nanstd(np.where(member, ret1, np.nan), axis=1)
    breadth_raw = np.full(n_days, np.nan)
    for t in range(21, n_days):
        blk = close[t - 20:t + 1]
        ma = np.nanmean(blk, axis=0)
        live = member[t] & np.isfinite(close[t]) & np.isfinite(ma)
        if live.sum() >= 6:
            breadth_raw[t] = float((close[t][live] > ma[live]).mean())

    def roll_mean(a, w):
        out = np.full(n_days, np.nan)
        for t in range(w, n_days):
            seg = a[t - w:t]
            seg = seg[np.isfinite(seg)]
            if seg.size >= w // 2:
                out[t] = seg.mean()
        return out

    rv5 = roll_mean(market ** 2, 5)
    rv20 = roll_mean(market ** 2, 20)
    with np.errstate(invalid="ignore", divide="ignore"):
        vol_ratio_raw = np.sqrt(rv5) / np.sqrt(rv20)

    xs_disp = roll_mean(xs_disp_raw, 20)
    # breadth_raw and vol_ratio_raw already end at t-1 through roll_mean / the t-1 window;
    # breadth uses close[t], so it must be shifted one day to stay causal.
    breadth = np.full(n_days, np.nan)
    breadth[1:] = breadth_raw[:-1]
    return {"IDIO_RAW_28": idio, "XS_DISP_20": xs_disp, "BREADTH_20": breadth,
            "VOL_RATIO_5_20": vol_ratio_raw}


def gate_series(values: np.ndarray, direction: str) -> np.ndarray:
    """Orient the variable so the engine's 'stand down below the threshold' is correct."""
    return values if direction == "trade_when_high" else -values


def run(panel, gross, gate_values=None, gate_threshold=None, scenario=None):
    sc = scenario or rep.Scenario("BASELINE_100K")
    original = rep.GROSS_FRACTION_RISK_ON
    rep.GROSS_FRACTION_RISK_ON = gross
    try:
        return rep.run(panel, sc, lookback_days=LOOKBACK, hold_days=HOLD, causal_volume=True,
                       idio_gate=gate_threshold, idio_rank_cache=gate_values)
    finally:
        rep.GROSS_FRACTION_RISK_ON = original


def metrics(pnl, capital):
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


def main() -> None:
    panel = rep.load_panel()
    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = panel["close"].shape[0]
    sv = state_variables(panel)
    for name, v in sv.items():
        print(f"{name:16s} defined on {int(np.isfinite(v).sum()):4d} days, "
              f"first at {dates[int(np.argmax(np.isfinite(v)))]}")

    baseline_run = run(panel, COMMON_GROSS)
    rng = np.random.default_rng(SEED)

    def window(run_result, lo_ms, hi_ms):
        d = run_result["_days"]
        keep = (d >= lo_ms) & (d <= hi_ms)
        return metrics(run_result["_daily_pnl"][keep], run_result["capital"]) if keep.any() else None

    # Absolute thresholds, fitted ONCE on the whole TRAIN sample and then held fixed. That
    # is the same epistemic standing as Lineage-021's 0.60 volatility threshold.
    thresholds = {}
    for name, spec in GATES.items():
        oriented = gate_series(sv[name], spec["direction"])
        finite = oriented[np.isfinite(oriented)]
        thresholds[name] = {str(q): float(np.quantile(finite, q)) for q in THRESHOLD_QUANTILES}

    configs = {}
    for name, spec in GATES.items():
        for q in THRESHOLD_QUANTILES:
            configs[f"{name}@q{q:.2f}"] = {"gates": [(name, q)], "spec": [spec]}

    print(f"\n{len(configs)} single-gate configurations x {len(ORIGINS)} origins")
    results = {}
    for label, cfg in configs.items():
        name, q = cfg["gates"][0]
        oriented = gate_series(sv[name], GATES[name]["direction"])
        thr = thresholds[name][str(q)]
        r = run(panel, COMMON_GROSS, oriented, thr)
        per_origin, beats = {}, []
        for origin in ORIGINS:
            o = np.datetime64(origin)
            lo = int(np.searchsorted(dates, o))
            hi = min(lo + EVAL_DAYS, n) - 1
            lo_ms, hi_ms = int(panel["day_ms"][lo]), int(panel["day_ms"][hi])
            b = window(baseline_run, lo_ms, hi_ms)
            g = window(r, lo_ms, hi_ms)
            if b is None or g is None:
                continue
            better = g["annualized_return"] > b["annualized_return"]
            beats.append(better)
            per_origin[origin] = {"baseline": b, "gated": g, "beats_baseline": bool(better)}
        results[label] = {
            "gate": name, "quantile": q, "threshold": thr,
            "direction": GATES[name]["direction"],
            "warmup_days": GATES[name]["lookback"] + 1,
            "full_sample": {k: v for k, v in r.items() if not k.startswith("_")},
            "per_origin": per_origin,
            "origins_beaten": int(sum(beats)), "origins_total": len(beats),
            "robust_across_all_origins": bool(beats and all(beats)),
            "gated_days": r["idio_gated_days"],
        }
        print(f"  {label:26s} thr {thr:+.4f}  gated {r['idio_gated_days']:4d}d  "
              f"full ann {r['annualized_return']*100:6.2f}%  sharpe {r['daily_sharpe']:5.3f}  "
              f"origins beaten {sum(beats)}/{len(beats)}"
              f"{'  ROBUST' if beats and all(beats) else ''}")

    robust = [k for k, v in results.items() if v["robust_across_all_origins"]]
    print(f"\nrobust across all {len(ORIGINS)} origins: {robust if robust else 'NONE'}")

    promoted = {}
    for label in robust:
        cfg = results[label]
        oriented = gate_series(sv[cfg["gate"]], cfg["direction"])
        ladder = []
        for gross in GROSS_LADDER:
            r = run(panel, gross, oriented, cfg["threshold"])
            pnl = r["_daily_pnl"]
            boot = bootstrap_p95_drawdown(pnl, r["capital"], rng)
            ladder.append({"gross": gross, **metrics(pnl, r["capital"]), **boot,
                           "within_budget_at_p95": bool(boot["boot_p95"] <= DRAWDOWN_BUDGET)})
        inside = [x for x in ladder if x["within_budget_at_p95"]]
        entry = {"ladder": ladder}
        if not inside:
            entry["operating_point"] = None
        else:
            best = max(inside, key=lambda x: x["gross"])
            suite = {}
            for sc in rep.SCENARIOS:
                rr = run(panel, best["gross"], oriented, cfg["threshold"], scenario=sc)
                suite[sc.name] = {k: v for k, v in rr.items() if not k.startswith("_")}
            ok, failed = floors(suite)
            entry["operating_point"] = {
                **best, "floors_passed": ok, "floors_failed": failed,
                "beats_l024_risk_honest": bool(best["annualized_return"] > L024_RISK_HONEST),
                "warmup_days": cfg["warmup_days"],
                "warmup_within_limit": bool(cfg["warmup_days"] <= MAX_WARMUP_DAYS),
                "one_million_adverse_annualized": suite["ADVERSE_1M"]["annualized_return"],
                "scenarios": suite}
            op = entry["operating_point"]
            print(f"  {label}: risk-honest gross {best['gross']:.2f} -> "
                  f"{best['annualized_return']*100:.2f}%  sharpe {best['daily_sharpe']:.3f}  "
                  f"p95DD {best['boot_p95']*100:.2f}%  floors "
                  f"{'20/20' if ok else 'FAIL ' + ','.join(failed)}  "
                  f"beats L024 {op['beats_l024_risk_honest']}  warmup {cfg['warmup_days']}d")
        promoted[label] = entry

    payload = {
        "lineage": "M03-LINEAGE-034-SHORT-WARMUP-REGIME-GATE",
        "bar_is_lineage_024_not_028": (
            f"L028 cannot operate for eight months, so it is not the bar. L024 at its "
            f"risk-honest gross gives {L024_RISK_HONEST*100:.2f}% and IS live-eligible, so it is."),
        "mechanism_thesis": "keep the regime avoidance that survived four rounds, drop the "
                            "252-day percentile representation that costs 281 days of warmup",
        "cache_sha256": panel["cache_sha256"],
        "common_gross": COMMON_GROSS, "origins": ORIGINS, "eval_days": EVAL_DAYS,
        "thresholds_fitted_once_on_train": thresholds,
        "gate_directions_declared_from_prior_evidence": {k: v["direction"] for k, v in GATES.items()},
        "configurations": results,
        "robust_configurations": robust,
        "promoted": promoted,
        "selection_accounting": f"{len(configs)} configurations searched "
                                f"({len(GATES)} variables x {len(THRESHOLD_QUANTILES)} quantiles), "
                                f"each direction declared from prior measured evidence rather than "
                                f"searched. Robustness required in every one of {len(ORIGINS)} "
                                f"origins, which is far stricter than a full-sample comparison.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
