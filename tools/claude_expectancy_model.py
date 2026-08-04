"""Walk-forward conditional expectancy: estimate magnitude, not rank.

Every candidate this project has produced ranks symbols by one statistic and takes the
top and bottom four at equal notional. A rank throws away magnitude, says nothing about
confidence, and forces the exposure decision into a separate hand-set table. This fits a
model of the forward return instead, so magnitude and confidence survive into size.

Lineage-025 already tried continuous sizing and lost to the crude binary overlay. Its
post-mortem is specific and is respected here: it averaged a strong conditioner with a
weak one, applied a LINEAR map to a strongly non-linear relation, and preserved mean
gross against the NOMINAL rather than the EFFECTIVE budget, so its headline gain was
leverage. This differs on all three counts -- the weights are fitted rather than
hand-mapped, the conditioners are chosen by regularised regression rather than averaged,
and the gross schedule is normalised causally against the effective multiplier of the
candidate it is compared with.

Honesty machinery, all of it load-bearing:

  LEAKAGE   the target at day t spans days t..t+h-1. A model used at day T is fitted
            only on samples whose target is fully realised before T, so t <= T - h.
            There is no other way to do this that is not cheating.
  NESTED    the ridge penalty is chosen by time-ordered inner validation INSIDE the
            training window only. The outer walk-forward never sees it.
  PROCEDURE the refit runs forward through the sample, so what is validated is the
            procedure, not a parameter someone picked with hindsight. This is the
            standard that retired RANGE_POS and closed Lineage-025.

What this is NOT: a clean out-of-sample result. The walk-forward runs over 2020-2024,
which is TRAIN and already spent. The procedure never peeks, but the period is not
virgin. Only the prospective runtime can supply that, and it is running.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
FEATURES = REPO / "data" / "derived" / "intraday" / "train_features.npz"
OUT = REPO / "data" / "derived" / "intraday" / "expectancy.npz"

# --- fixed before any number was computed ------------------------------------------
HORIZON_DAYS = 5              # matches the hold of Lineage-024/026/028
REFIT_EVERY = 21
MIN_TRAIN_DAYS = 378          # about fifteen months before the first prediction
RIDGE_GRID = [3.0, 10.0, 30.0, 100.0, 300.0, 1000.0]
INNER_VALIDATION_FRACTION = 0.25
MIN_UNIVERSE = 8
WALK_FORWARD_SPLIT = np.datetime64("2023-01-01")


def load() -> dict:
    z = np.load(FEATURES, allow_pickle=True)
    return {k: z[k] for k in z.files}


def cross_sectional_z(X: np.ndarray, eligible: np.ndarray) -> np.ndarray:
    """Z-score each feature within each day's eligible universe.

    This is what makes the fit robust to the level drift that killed the absolute
    dispersion threshold: only a symbol's position relative to its peers that day
    enters the model, never the raw level of anything.
    """
    out = np.full_like(X, np.nan, dtype=np.float64)
    n_days = X.shape[0]
    for t in range(n_days):
        idx = np.nonzero(eligible[t])[0]
        if idx.size < MIN_UNIVERSE:
            continue
        blk = X[t, idx, :].astype(np.float64)
        med = np.nanmedian(blk, axis=0)
        blk = np.where(np.isfinite(blk), blk, med)
        mu = blk.mean(axis=0)
        sd = blk.std(axis=0, ddof=1)
        sd = np.where(sd > 1e-12, sd, np.nan)
        z = (blk - mu) / sd
        # Winsorise at three cross-sectional sigma: crypto features have fat tails and
        # one delisting-day outlier would otherwise dominate a whole refit.
        out[t, idx, :] = np.clip(z, -3.0, 3.0)
    return out


def forward_target(close: np.ndarray, eligible: np.ndarray, h: int) -> np.ndarray:
    """Cross-sectionally demeaned, dispersion-standardised forward h-day return.

    Standardising by the day's cross-sectional dispersion stops high-volatility days
    from dominating the fit, which would otherwise make the model a volatility detector
    rather than a return predictor.
    """
    n_days, n_sym = close.shape
    y = np.full((n_days, n_sym), np.nan)
    for t in range(1, n_days - h):
        base, fwd = close[t - 1], close[t - 1 + h]
        idx = np.nonzero(eligible[t] & np.isfinite(base) & np.isfinite(fwd) & (base > 0))[0]
        if idx.size < MIN_UNIVERSE:
            continue
        r = fwd[idx] / base[idx] - 1.0
        d = r - r.mean()
        sd = d.std(ddof=1)
        if sd > 1e-12:
            y[t, idx] = d / sd
    return y


def ridge(X: np.ndarray, y: np.ndarray, alpha: float) -> np.ndarray:
    """Closed-form ridge with no intercept; features and target are already centred."""
    n_feat = X.shape[1]
    gram = X.T @ X + alpha * np.eye(n_feat)
    return np.linalg.solve(gram, X.T @ y)


def pick_alpha(X: np.ndarray, y: np.ndarray, groups: np.ndarray) -> tuple[float, dict]:
    """Time-ordered inner validation, strictly inside the training window."""
    order = np.unique(groups)
    cut = order[int(len(order) * (1.0 - INNER_VALIDATION_FRACTION))]
    tr, va = groups < cut, groups >= cut
    if tr.sum() < 200 or va.sum() < 50:
        return RIDGE_GRID[len(RIDGE_GRID) // 2], {"fallback": True}
    scores = {}
    for a in RIDGE_GRID:
        beta = ridge(X[tr], y[tr], a)
        pred = X[va] @ beta
        sd = pred.std()
        scores[a] = float(np.corrcoef(pred, y[va])[0, 1]) if sd > 1e-12 else -1.0
    best = max(scores, key=scores.get)
    return best, {"scores": {str(k): round(v, 5) for k, v in scores.items()}}


def fit_walk_forward(Z: np.ndarray, y: np.ndarray, eligible: np.ndarray) -> dict:
    n_days, n_sym, n_feat = Z.shape
    mu = np.full((n_days, n_sym), np.nan)
    refits = []
    day_idx = np.arange(n_days)

    usable = np.isfinite(Z).all(axis=2) & np.isfinite(y) & eligible
    for start in range(MIN_TRAIN_DAYS, n_days, REFIT_EVERY):
        # The target at day t is realised at t+h-1, so a model used from `start` may only
        # learn from days whose target completed strictly before `start`.
        train_cut = start - HORIZON_DAYS
        rows = np.nonzero(usable[:train_cut])
        if rows[0].size < 500:
            continue
        Xtr = Z[rows[0], rows[1], :]
        ytr = y[rows[0], rows[1]]
        alpha, diag = pick_alpha(Xtr, ytr, rows[0])
        beta = ridge(Xtr, ytr, alpha)

        stop = min(start + REFIT_EVERY, n_days)
        block = day_idx[start:stop]
        for t in block:
            idx = np.nonzero(eligible[t] & np.isfinite(Z[t]).all(axis=1))[0]
            if idx.size < MIN_UNIVERSE:
                continue
            p = Z[t, idx, :] @ beta
            mu[t, idx] = p - p.mean()
        refits.append({"from_day": int(start), "train_rows": int(rows[0].size),
                       "alpha": float(alpha), "beta": beta.tolist(), **diag})
    return {"mu": mu, "refits": refits}


def information_coefficient(mu: np.ndarray, y: np.ndarray, days: np.ndarray) -> dict:
    """Daily cross-sectional Pearson IC of prediction against realised target."""
    per_day = []
    for t in range(mu.shape[0]):
        idx = np.nonzero(np.isfinite(mu[t]) & np.isfinite(y[t]))[0]
        if idx.size < MIN_UNIVERSE:
            per_day.append(np.nan)
            continue
        a, b = mu[t, idx], y[t, idx]
        if a.std() < 1e-12 or b.std() < 1e-12:
            per_day.append(np.nan)
            continue
        per_day.append(float(np.corrcoef(a, b)[0, 1]))
    ic = np.array(per_day)
    dates = days.astype("datetime64[ms]").astype("datetime64[D]")
    ok = np.isfinite(ic)

    def block(mask):
        v = ic[mask & ok]
        if v.size < 20:
            return {"n": int(v.size)}
        # Targets overlap h days, so the naive t-statistic is inflated. Deflate by
        # sqrt(h), the standard correction for h-fold overlap.
        return {"n": int(v.size), "mean_ic": float(v.mean()),
                "t_stat_overlap_adjusted": float(v.mean() / v.std(ddof=1)
                                                 * np.sqrt(v.size / HORIZON_DAYS)),
                "share_positive": float((v > 0).mean())}

    early = dates < WALK_FORWARD_SPLIT
    years = dates.astype("datetime64[Y]").astype(int) + 1970
    return {"full": block(np.ones_like(ok)), "in_2020_22": block(early),
            "out_2023_24": block(~early),
            "by_year": {str(int(yy)): block(years == yy) for yy in np.unique(years)}}


def main() -> None:
    data = load()
    X, S = data["features"], data["states"]
    names = [str(x) for x in data["feature_names"]]
    days = data["day_ms"]

    z = np.load(REPO / "data" / "derived" / "intraday" / "train_15m_panel.npz", allow_pickle=True)
    close_bars = z["close"]
    from claude_intraday_features import daily_aggregates  # noqa: E402
    agg = daily_aggregates({k: z[k] for k in z.files})
    close = agg["close"]
    eligible = agg["live"] & np.isfinite(close)

    print(f"features {X.shape}, eligible symbol-days {int(eligible.sum()):,}")
    Z = cross_sectional_z(X, eligible)
    y = forward_target(close, eligible, HORIZON_DAYS)
    print(f"standardised features and target ready; usable rows "
          f"{int((np.isfinite(Z).all(axis=2) & np.isfinite(y)).sum()):,}")

    fit = fit_walk_forward(Z, y, eligible)
    mu = fit["mu"]
    print(f"walk-forward complete: {len(fit['refits'])} refits, "
          f"{int(np.isfinite(mu).any(axis=1).sum())} predicted days")

    ic = information_coefficient(mu, y, days)

    # Benchmark: the incumbent signal scored the same way, so the comparison is of
    # signal quality alone and not of anything downstream.
    k = names.index("MOM_14")
    bench = np.full_like(mu, np.nan)
    predicted = np.isfinite(mu).any(axis=1)
    for t in np.nonzero(predicted)[0]:
        idx = np.nonzero(eligible[t] & np.isfinite(Z[t, :, k]))[0]
        if idx.size >= MIN_UNIVERSE:
            bench[t, idx] = Z[t, idx, k] - Z[t, idx, k].mean()
    ic_bench = information_coefficient(bench, y, days)

    betas = np.array([r["beta"] for r in fit["refits"]])
    stability = {
        n: {"mean_beta": float(betas[:, i].mean()),
            "sign_agreement": float(max((betas[:, i] > 0).mean(), (betas[:, i] < 0).mean())),
            "mean_abs_beta": float(np.abs(betas[:, i]).mean())}
        for i, n in enumerate(names)
    }
    ranked = sorted(stability.items(), key=lambda kv: -kv[1]["mean_abs_beta"])

    np.savez_compressed(OUT, mu=mu, target=y, states=S, day_ms=days,
                        symbols=data["symbols"], eligible=eligible,
                        rv20=X[:, :, names.index("RV_20")],
                        benchmark=bench)

    report = {
        "horizon_days": HORIZON_DAYS,
        "refit_every_days": REFIT_EVERY,
        "min_train_days": MIN_TRAIN_DAYS,
        "ridge_grid": RIDGE_GRID,
        "alpha_selection": "time-ordered inner validation inside the training window only",
        "leakage_rule": "a model used from day T learns only from days t <= T - h, so every "
                        "training target is fully realised before the first prediction",
        "refits": len(fit["refits"]),
        "alphas_chosen": [r["alpha"] for r in fit["refits"]],
        "model_ic": ic,
        "benchmark_mom14_ic": ic_bench,
        "feature_importance_top10": {n: v for n, v in ranked[:10]},
        "feature_stability_all": stability,
        "not_a_clean_holdout": "the walk-forward runs over 2020-2024, which is TRAIN and "
                               "already spent. The procedure never peeks, but the period is "
                               "not virgin. Only the prospective runtime supplies that.",
    }
    (OUT.parent / "expectancy.report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True, default=float), encoding="utf-8")

    print("\nmodel IC      full {mean_ic:+.5f}  t {t_stat_overlap_adjusted:+.2f}  "
          "pos {share_positive:.3f}".format(**ic["full"]))
    print("benchmark IC  full {mean_ic:+.5f}  t {t_stat_overlap_adjusted:+.2f}  "
          "pos {share_positive:.3f}".format(**ic_bench["full"]))
    for w in ("in_2020_22", "out_2023_24"):
        print(f"  {w}: model {ic[w].get('mean_ic', float('nan')):+.5f} "
              f"(t {ic[w].get('t_stat_overlap_adjusted', float('nan')):+.2f})   "
              f"benchmark {ic_bench[w].get('mean_ic', float('nan')):+.5f} "
              f"(t {ic_bench[w].get('t_stat_overlap_adjusted', float('nan')):+.2f})")
    print("\ntop features by mean |beta|:")
    for n, v in ranked[:12]:
        print(f"  {n:20s} beta {v['mean_beta']:+.4f}  sign agreement {v['sign_agreement']:.2f}")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
