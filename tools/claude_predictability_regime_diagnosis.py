"""Why did predictability collapse between 2021-2022 and 2023-2024?

Two independent architectures showed the same signature -- the cross-sectional intraday
model went IC +0.043 to +0.016, and the BTC directional model went +0.110 to +0.000 at
horizon 5 and +0.201 to -0.088 at horizon 21. That is now a priority hypothesis rather
than a curiosity, because if 2020-2024 predictability is genuinely broken in its second
half then EVERY candidate this project validated on it is suspect, including Lineage-028.

Four explanations compete and they have different consequences, so they must be
separated rather than asserted:

  REGIME        the market genuinely became less predictable. Consequence: nothing
                fitted on 2020-2024 should be trusted forward.
  DATA          something about the data changed -- coverage, composition, quality.
                Consequence: fix the data, the models may be fine.
  SPECIFICATION the model form is wrong and the early window's success was luck.
                Consequence: the architecture is at fault, not the market.
  CONCENTRATION the early IC comes from a handful of days. Consequence: there was
                never a degradation, only a small-sample illusion.

Six tests, declared before any of them runs. The discriminating one is T6.

  T1  fixed never-fitted signals, IC by window. If simple signals hold up while fitted
      models degrade, the fault is specification and not the market.
  T2  concentration and a bootstrap confidence interval on the early IC. If the intervals
      overlap, there is no degradation to explain.
  T3  volatility scaling. IC is scale free but money is not, so a constant IC in a
      lower-volatility regime still earns less.
  T4  data integrity by window: coverage, live symbols, composition churn.
  T5  eight half-year buckets instead of two windows, because two cannot distinguish a
      step change from a trend from one bad bucket.
  T6  coefficient transplant. Apply EARLY-fitted coefficients to LATE data. If they do as
      badly as late-fitted ones, the relationship itself changed (regime). If they do
      well, the refit drifted and the fault is estimation, not the world.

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
from claude_btc_sensors import FEATURES, HORIZONS  # noqa: E402
from claude_l032_btc_directional import (  # noqa: E402
    MIN_TRAIN_DAYS, REFIT_EVERY, VOL_FLOOR, WALK_FORWARD_SPLIT, pick_alpha, ridge,
)

BTC_FEATURES = REPO / "data" / "derived" / "btc_sensors" / "btc_features.npz"
L030_REPORT = REPO / "data" / "derived" / "intraday" / "expectancy.report.json"
OUT = REPO / "artifacts" / "results" / "m03_predictability_regime_diagnosis.json"

SYMBOL = "BTCUSDT"
FOCUS_HORIZON = 5
N_BOOT_IC = 5000
BOOT_BLOCK = 20
SEED = 20260803
# Fixed signals: never fitted, never selected, each one already used in this project.
FIXED_SIGNALS = {
    "MOM_14_equivalent_RET_21": "RET_21",
    "REVERSAL_RET_1": "RET_1",
    "TREND_DIST_MA_63": "DIST_MA_63",
    "CROWDING_FUNDING_21": "FUNDING_21",
    "BREADTH_MA21": "BREADTH_MA21",
    "VOL_EXPAND": "VOL_EXPAND",
}


def ic(pred: np.ndarray, real: np.ndarray) -> float | None:
    ok = np.isfinite(pred) & np.isfinite(real)
    if ok.sum() < 60 or pred[ok].std() < 1e-12 or real[ok].std() < 1e-12:
        return None
    return float(np.corrcoef(pred[ok], real[ok])[0, 1])


def block_bootstrap_ic(pred, real, rng, n_boot=N_BOOT_IC, block=BOOT_BLOCK):
    """Circular block bootstrap on the IC, so overlapping targets do not fake precision."""
    ok = np.isfinite(pred) & np.isfinite(real)
    p, r = pred[ok], real[ok]
    n = p.size
    if n < 120:
        return None
    n_blocks = int(np.ceil(n / block))
    out = np.empty(n_boot)
    for b in range(n_boot):
        starts = rng.integers(0, n, size=n_blocks)
        idx = (starts[:, None] + np.arange(block)[None, :]).ravel()[:n] % n
        pp, rr = p[idx], r[idx]
        out[b] = np.corrcoef(pp, rr)[0, 1] if pp.std() > 1e-12 and rr.std() > 1e-12 else 0.0
    lo, med, hi = (float(v) for v in np.percentile(out, [2.5, 50, 97.5]))
    return {"ci_lo": lo, "median": med, "ci_hi": hi}


def main() -> None:
    z = np.load(BTC_FEATURES, allow_pickle=True)
    day_ms = z["day_ms"]
    X = z[f"{SYMBOL}__features"]
    close = z[f"{SYMBOL}__close"]
    rv = z[f"{SYMBOL}__rv"]
    target = z[f"{SYMBOL}__target_fwd_{FOCUS_HORIZON}"]
    dates = day_ms.astype("datetime64[ms]").astype("datetime64[D]")
    early_mask = dates < WALK_FORWARD_SPLIT
    n = close.shape[0]
    rng = np.random.default_rng(SEED)
    report = {}

    # ---- T1: fixed, never-fitted signals ---------------------------------------
    t1 = {}
    for label, feat in FIXED_SIGNALS.items():
        col = X[:, FEATURES.index(feat)]
        t1[label] = {"full": ic(col, target),
                     "in_2020_22": ic(col[early_mask], target[early_mask]),
                     "out_2023_24": ic(col[~early_mask], target[~early_mask])}
    held_up = [k for k, v in t1.items()
               if v["in_2020_22"] is not None and v["out_2023_24"] is not None
               and abs(v["out_2023_24"]) >= 0.5 * abs(v["in_2020_22"])]
    l030 = json.loads(L030_REPORT.read_text(encoding="utf-8"))
    report["T1_fixed_signals"] = {
        "per_signal": t1,
        "signals_retaining_at_least_half_their_early_ic": held_up,
        "count_retained": len(held_up), "count_total": len(t1),
        "cross_sectional_control_from_lineage_030": {
            "fitted_model": {"early": l030["model_ic"]["in_2020_22"]["mean_ic"],
                             "late": l030["model_ic"]["out_2023_24"]["mean_ic"]},
            "fixed_momentum_14": {"early": l030["benchmark_mom14_ic"]["in_2020_22"]["mean_ic"],
                                  "late": l030["benchmark_mom14_ic"]["out_2023_24"]["mean_ic"]},
            "reading": "the fixed signal IMPROVED late while the fitted model degraded, which is "
                       "evidence against a market-wide loss of predictability and for something "
                       "specific to the fitted models.",
        },
    }
    print("T1 fixed signals, IC early -> late:")
    for k, v in t1.items():
        e, l = v["in_2020_22"], v["out_2023_24"]
        print(f"  {k:26s} {e:+.4f} -> {l:+.4f}" if e is not None and l is not None
              else f"  {k:26s} insufficient")
    print(f"  retained at least half: {len(held_up)}/{len(t1)}  {held_up}")

    # ---- T2: concentration and a confidence interval ----------------------------
    # Refit the walk-forward model once so its predictions can be interrogated.
    scale = np.where(np.isfinite(rv), np.nan, np.nan)
    rv21 = np.full(n, np.nan)
    for t in range(22, n):
        seg = rv[t - 21:t]
        seg = seg[np.isfinite(seg)]
        if seg.size >= 10:
            rv21[t] = float(np.sqrt(max(seg.mean(), 0.0) * rep.ANNUALIZATION_DAYS))
    scale = np.where(np.isfinite(rv21) & (rv21 > VOL_FLOOR), rv21, np.nan) \
        * np.sqrt(FOCUS_HORIZON / 365.25)
    y = target / scale
    usable = np.isfinite(y) & np.isfinite(X).all(axis=1)

    mu = np.full(n, np.nan)
    beta_by_refit, refit_start = [], []
    for start in range(MIN_TRAIN_DAYS, n, REFIT_EVERY):
        cut = start - FOCUS_HORIZON
        rows = np.nonzero(usable[:cut])[0]
        if rows.size < 300:
            continue
        a = pick_alpha(X[rows], y[rows], rows)
        b = ridge(X[rows], y[rows], a)
        beta_by_refit.append(b)
        refit_start.append(start)
        stop = min(start + REFIT_EVERY, n)
        blk = np.arange(start, stop)
        live = blk[np.isfinite(X[blk]).all(axis=1) & np.isfinite(scale[blk])]
        mu[live] = (X[live] @ b) * scale[live]

    ci_early = block_bootstrap_ic(mu[early_mask], target[early_mask], rng)
    ci_late = block_bootstrap_ic(mu[~early_mask], target[~early_mask], rng)
    conc = {}
    for drop in (0.01, 0.05, 0.10):
        ok = np.isfinite(mu) & np.isfinite(target) & early_mask
        contrib = np.abs(mu[ok] - np.nanmean(mu[ok])) * np.abs(target[ok] - np.nanmean(target[ok]))
        thresh = np.quantile(contrib, 1.0 - drop)
        keep = contrib < thresh
        p, r = mu[ok][keep], target[ok][keep]
        conc[f"early_ic_dropping_top_{int(drop*100)}pct_days"] = (
            float(np.corrcoef(p, r)[0, 1]) if p.std() > 1e-12 and r.std() > 1e-12 else None)
    overlap = bool(ci_early and ci_late and ci_early["ci_lo"] <= ci_late["ci_hi"]
                   and ci_late["ci_lo"] <= ci_early["ci_hi"])
    report["T2_concentration_and_uncertainty"] = {
        "early_ic_ci": ci_early, "late_ic_ci": ci_late,
        "confidence_intervals_overlap": overlap,
        "concentration": conc,
        "reading": ("if the intervals overlap there is no degradation to explain, only a "
                    "small-sample illusion. If dropping 1-5% of days destroys the early IC, "
                    "the early window was a handful of events.")}
    print(f"\nT2 early IC 95% CI {ci_early}  late {ci_late}  overlap={overlap}")
    print(f"  concentration: {conc}")

    # ---- T3: volatility scaling -------------------------------------------------
    with np.errstate(invalid="ignore", divide="ignore"):
        btc_ret = close / np.roll(close, 1) - 1.0
    btc_ret[0] = np.nan
    t3 = {}
    for label, m in (("in_2020_22", early_mask), ("out_2023_24", ~early_mask)):
        r = btc_ret[m]
        r = r[np.isfinite(r)]
        t3[label] = {"btc_annualised_vol": float(r.std(ddof=1) * np.sqrt(rep.ANNUALIZATION_DAYS)),
                     "btc_annualised_return": float(r.mean() * rep.ANNUALIZATION_DAYS),
                     "mean_abs_daily_move": float(np.abs(r).mean())}
    ratio = t3["out_2023_24"]["btc_annualised_vol"] / t3["in_2020_22"]["btc_annualised_vol"]
    t3["late_over_early_vol_ratio"] = float(ratio)
    t3["reading"] = ("IC is scale free but money is not. A constant IC in a regime with this vol "
                     "ratio would earn proportionally less, so part of any economic degradation "
                     "is arithmetic rather than predictive.")
    report["T3_volatility_scaling"] = t3
    print(f"\nT3 BTC vol early {t3['in_2020_22']['btc_annualised_vol']:.3f} -> "
          f"late {t3['out_2023_24']['btc_annualised_vol']:.3f}  ratio {ratio:.3f}")

    # ---- T4: data integrity ------------------------------------------------------
    iz = np.load(REPO / "data" / "derived" / "intraday" / "train_15m_panel.npz", allow_pickle=True)
    bars = np.isfinite(iz["close"])
    frozen = rep.load_panel()
    t4 = {}
    for label, m in (("in_2020_22", early_mask), ("out_2023_24", ~early_mask)):
        t4[label] = {
            "bar_coverage_fraction": float(bars[m].mean()),
            "mean_bars_per_symbol_day": float(bars[m].sum(axis=2)[bars[m].any(axis=2)].mean()),
            "mean_live_symbols_per_day": float(frozen["membership"][m].sum(axis=1).mean()),
            "btc_feature_availability": float(np.isfinite(X[m]).mean()),
        }
    churn = frozen["membership"][1:] != frozen["membership"][:-1]
    t4["universe_churn_per_day"] = {
        "in_2020_22": float(churn[early_mask[1:]].sum(axis=1).mean()),
        "out_2023_24": float(churn[~early_mask[1:]].sum(axis=1).mean())}
    t4["reading"] = ("if coverage, bars per day, live symbols and churn are stable across the two "
                     "windows, data deterioration is not the explanation.")
    report["T4_data_integrity"] = t4
    print(f"\nT4 coverage {t4['in_2020_22']['bar_coverage_fraction']:.4f} -> "
          f"{t4['out_2023_24']['bar_coverage_fraction']:.4f}   live symbols "
          f"{t4['in_2020_22']['mean_live_symbols_per_day']:.2f} -> "
          f"{t4['out_2023_24']['mean_live_symbols_per_day']:.2f}")

    # ---- T5: eight half-year buckets ---------------------------------------------
    halves = ((dates.astype("datetime64[M]").astype(int) // 6))
    t5 = {}
    for h in np.unique(halves):
        m = halves == h
        if m.sum() < 60:
            continue
        label = str(dates[m][0])[:7]
        t5[label] = {"n": int(m.sum()), "model_ic": ic(mu[m], target[m]),
                     "fixed_trend_ic": ic(X[m, FEATURES.index("DIST_MA_63")], target[m]),
                     "btc_vol": float(np.nanstd(btc_ret[m], ddof=1) * np.sqrt(rep.ANNUALIZATION_DAYS))}
    report["T5_half_year_buckets"] = {
        "buckets": t5,
        "reading": "two windows cannot distinguish a step change from a trend from one bad "
                   "bucket. Eight can."}
    print("\nT5 half-year buckets (model IC / fixed-trend IC / BTC vol):")
    for k, v in t5.items():
        mi = f"{v['model_ic']:+.4f}" if v["model_ic"] is not None else "  n/a "
        fi = f"{v['fixed_trend_ic']:+.4f}" if v["fixed_trend_ic"] is not None else "  n/a "
        print(f"  {k}  n={v['n']:3d}  model {mi}  fixed {fi}  vol {v['btc_vol']:.3f}")

    # ---- T6: coefficient transplant, the discriminating test ---------------------
    early_refits = [b for b, s in zip(beta_by_refit, refit_start) if dates[s] < WALK_FORWARD_SPLIT]
    late_refits = [b for b, s in zip(beta_by_refit, refit_start) if dates[s] >= WALK_FORWARD_SPLIT]
    t6 = {"n_early_refits": len(early_refits), "n_late_refits": len(late_refits)}
    if early_refits and late_refits:
        b_early = np.mean(np.array(early_refits), axis=0)
        b_late = np.mean(np.array(late_refits), axis=0)
        late_ok = (~early_mask) & np.isfinite(scale) & np.isfinite(X).all(axis=1)
        pred_e = np.full(n, np.nan)
        pred_l = np.full(n, np.nan)
        pred_e[late_ok] = (X[late_ok] @ b_early) * scale[late_ok]
        pred_l[late_ok] = (X[late_ok] @ b_late) * scale[late_ok]
        early_ok = early_mask & np.isfinite(scale) & np.isfinite(X).all(axis=1)
        pred_e_on_early = np.full(n, np.nan)
        pred_e_on_early[early_ok] = (X[early_ok] @ b_early) * scale[early_ok]
        t6.update({
            "early_coefficients_on_early_data": ic(pred_e_on_early, target),
            "early_coefficients_on_late_data": ic(pred_e, target),
            "late_coefficients_on_late_data": ic(pred_l, target),
            "coefficient_cosine_similarity": float(
                b_early @ b_late / max(np.linalg.norm(b_early) * np.linalg.norm(b_late), 1e-12)),
            "coefficient_sign_agreement": float((np.sign(b_early) == np.sign(b_late)).mean()),
        })
        t6["reading"] = (
            "if EARLY coefficients applied to LATE data do about as badly as LATE coefficients "
            "applied to LATE data, the relationship itself changed and the explanation is REGIME. "
            "If early coefficients do well on late data, the refit drifted and the explanation is "
            "ESTIMATION, not the world. High cosine similarity with poor late performance points "
            "at regime; low similarity points at estimation instability.")
    report["T6_coefficient_transplant"] = t6
    print("\nT6 coefficient transplant:")
    for k in ("early_coefficients_on_early_data", "early_coefficients_on_late_data",
              "late_coefficients_on_late_data", "coefficient_cosine_similarity",
              "coefficient_sign_agreement"):
        if k in t6 and t6[k] is not None:
            print(f"  {k:38s} {t6[k]:+.4f}")

    payload = {
        "question": "is the 2021-2022 to 2023-2024 predictability collapse regime, data, "
                    "specification or concentration",
        "focus_horizon_days": FOCUS_HORIZON,
        "walk_forward_split": str(WALK_FORWARD_SPLIT),
        "tests_declared_before_running": ["T1 fixed signals", "T2 concentration and CI",
                                          "T3 volatility scaling", "T4 data integrity",
                                          "T5 half-year buckets",
                                          "T6 coefficient transplant (discriminating)"],
        **report,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
