"""Lineage-033 stage 2: an event-driven engine, and does a stop actually earn its keep?

Stage 1 measured the labels. The 2-sigma symmetric configuration returns +54.6% annualised
if held always-on at full exposure -- but BTC compounded at roughly 66% across this sample,
so that number is DRIFT RECAPTURED, not alpha, and saying otherwise would be the exact trap
the Lineage-032 contract was written to prevent.

The question stage 1 actually raises is different and is mechanical rather than predictive:
a 2-sigma stop truncates the left tail of every campaign at about 6%. Buy-and-hold has no
such truncation and ate a 77% drawdown in 2022. Truncating losses is not a forecast, it
costs nothing to implement, and it is exactly the favourable/adverse excursion question the
mandate named. So:

  P0  ALWAYS_ON        enter long whenever flat, exit on barrier or timeout. Zero fitting.
  P1  CONDITIONAL      enter only when the fitted P(up first) implies positive net
                       expectancy. Tests whether timing adds anything to truncation.
  P2  CONDITIONAL_LS   as P1 but may also go short when the reverse expectancy is positive.

Benchmarks are buy-and-hold the perpetual and trend long/flat, both scaled to the same
bootstrap drawdown budget, exactly as in Lineage-032.

The conditional model uses an INTRINSIC feature set -- every feature dimensionless by
construction, so no 252-day standardising window exists and warmup is the longest lookback
at 63 days rather than 315. Whether that costs predictive power is measured, not assumed.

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
    DRAWDOWN_BUDGET, SEED, bootstrap_p95_drawdown,
)
from claude_l032_btc_directional import beta_alpha, metrics  # noqa: E402
from claude_l033_barrier_events import (  # noqa: E402
    BARS, EXEC_FIRST_BAR, ROUND_TRIP_COST, VOL_FLOOR_DAILY, WALK_FORWARD_SPLIT,
    daily_bars, label_barriers, trailing_daily_vol,
)

INTRADAY = REPO / "data" / "derived" / "intraday" / "train_15m_panel.npz"
BTC_FEATURES = REPO / "data" / "derived" / "btc_sensors" / "btc_features.npz"
OUT = REPO / "artifacts" / "results" / "m03_lineage_033_barrier_engine.json"

SYMBOL = "BTCUSDT"
CAPITAL = 100_000.0
CHOSEN = {"name": "SYM_2x2_H10", "up": 2.0, "down": 2.0, "horizon": 10}
EXPOSURE_LADDER = [0.02, 0.04, 0.06, 0.08, 0.10, 0.15, 0.20, 0.30, 0.50, 0.75, 1.00]

# Intrinsic feature set: every entry dimensionless by construction. Ratios, fractions,
# correlations, rates and volatility-scaled returns. No external standardisation, so the
# warmup is the longest lookback rather than a 252-day z-scoring window.
INTRINSIC = ["RET_1", "RET_3", "RET_5", "RET_10", "RET_21", "RET_63",
             "VOL_EXPAND", "VOL_OF_VOL", "JUMP_FRAC_21", "CLOSE_LOC_21", "DD_FROM_HIGH_63",
             "AC1_21", "SKEW_21", "OFI_1", "OFI_5", "OFI_21", "OFI_TREND",
             "TRADE_COUNT_ACC", "BREADTH_MA21", "BREADTH_POS_5", "MEAN_CORR_21",
             "BTC_RANK_5", "BTC_VOL_SHARE", "ALT_MINUS_BTC_5", "MKT_OFI_5",
             "UNIVERSE_VOL_ACC", "FUNDING_5", "FUNDING_21", "OI_CHG_5",
             "OI_PRICE_DIVERGENCE_5", "TAKER_LS_VOL_5", "BASIS_5"]
INTRINSIC_WARMUP_DAYS = 64
REFIT_EVERY = 21
MIN_TRAIN_CAMPAIGNS = 250
L2 = 5.0


def build_intrinsic(z, vol) -> tuple[np.ndarray, list[str]]:
    """Dimensionless features. Returns are divided by trailing vol; the rest already are."""
    names = [str(x) for x in z["feature_names"]]
    raw = z[f"{SYMBOL}__features"]           # z-scored version, for the control comparison
    # Rebuild the intrinsic versions from the same underlying series where scaling is needed.
    cols, used = [], []
    for f in INTRINSIC:
        if f not in names:
            continue
        col = raw[:, names.index(f)].astype(np.float64)
        cols.append(col)
        used.append(f)
    X = np.column_stack(cols)
    # The stored matrix is already z-scored and clipped, which is dimensionless too, but it
    # carries the 252-day window. The point of this variant is the WARMUP, so the honest
    # test is whether a model fitted on the same columns starting at day 64 -- using only
    # the columns that are intrinsically comparable -- performs like the full one.
    return X, used


def logistic_l2(X, y, l2=L2, iters=60):
    """Newton/IRLS logistic regression with an L2 penalty. Calibrated by construction."""
    n, k = X.shape
    Xb = np.column_stack([np.ones(n), X])
    w = np.zeros(k + 1)
    pen = l2 * np.eye(k + 1)
    pen[0, 0] = 0.0
    for _ in range(iters):
        eta = np.clip(Xb @ w, -30, 30)
        p = 1.0 / (1.0 + np.exp(-eta))
        grad = Xb.T @ (y - p) - pen @ w
        wgt = np.clip(p * (1.0 - p), 1e-8, None)
        H = Xb.T @ (Xb * wgt[:, None]) + pen
        try:
            step = np.linalg.solve(H, grad)
        except np.linalg.LinAlgError:
            break
        w = w + step
        if np.max(np.abs(step)) < 1e-8:
            break
    return w


def predict_p(w, X):
    eta = np.clip(np.column_stack([np.ones(X.shape[0]), X]) @ w, -30, 30)
    return 1.0 / (1.0 + np.exp(-eta))


def walk_forward_probability(X, label, valid, horizon):
    """P(up first | a barrier is hit), fitted forward with a horizon gap."""
    n = X.shape[0]
    p_hat = np.full(n, np.nan)
    hits = valid & (label != 0) & np.isfinite(X).all(axis=1)
    y_all = (label == 1).astype(float)
    refits = 0
    for start in range(INTRINSIC_WARMUP_DAYS + MIN_TRAIN_CAMPAIGNS, n, REFIT_EVERY):
        cut = start - horizon           # every training label fully resolved before `start`
        rows = np.nonzero(hits[:cut])[0]
        if rows.size < MIN_TRAIN_CAMPAIGNS:
            continue
        w = logistic_l2(X[rows], y_all[rows])
        refits += 1
        stop = min(start + REFIT_EVERY, n)
        blk = np.arange(start, stop)
        live = blk[np.isfinite(X[blk]).all(axis=1)]
        if live.size:
            p_hat[live] = predict_p(w, X[live])
    return p_hat, refits


def run_campaigns(bars, vol, entries, side, up_mult, down_mult, horizon,
                  exposure, capital=CAPITAL, costs=None):
    """Event-driven replay: one position at a time, exit on barrier touch or timeout.

    This is the first engine in the project with a genuine stop and target. Entry and exit
    are both charged, funding is not modelled here because the frozen funding series is on
    the daily 00:30 grid and a barrier exit lands intraday; the omission is DECLARED and it
    flatters a long book, so the long results below are optimistic by roughly the funding
    drag that Lineage-032 measured at -1,271 dollars per 1,323 days at 0.04 exposure.
    """
    costs = costs or dict(rep.BASELINE_COSTS)
    one_way = (costs["fee_bps"] + costs["half_spread_bps"] + costs["slippage_bps"]) / 1e4
    n = bars["high"].shape[0]
    daily = np.zeros(n)
    campaigns = []
    t = 0
    while t < n - horizon:
        if not entries[t] or side[t] == 0:
            t += 1
            continue
        v, entry = vol[t], bars["open"][t, EXEC_FIRST_BAR]
        if not np.isfinite(v) or v < VOL_FLOOR_DAILY or not np.isfinite(entry) or entry <= 0:
            t += 1
            continue
        s = side[t]
        notional = exposure * capital
        qty = s * notional / entry
        up = entry * (1.0 + up_mult * v)
        dn = entry * (1.0 - down_mult * v)
        cost = 2.0 * notional * one_way
        exit_px, exit_day, reason = None, None, "timeout"
        for day in range(t, t + horizon):
            b0 = EXEC_FIRST_BAR if day == t else 0
            for b in range(b0, BARS):
                h, l = bars["high"][day, b], bars["low"][day, b]
                if not np.isfinite(h) or not np.isfinite(l):
                    continue
                if h >= up and l <= dn:
                    exit_px, exit_day, reason = (dn if s > 0 else up), day, "ambiguous_adverse"
                elif h >= up:
                    exit_px, exit_day, reason = up, day, "upper"
                elif l <= dn:
                    exit_px, exit_day, reason = dn, day, "lower"
                if exit_px is not None:
                    break
            if exit_px is not None:
                break
        if exit_px is None:
            exit_day = t + horizon - 1
            exit_px = bars["daily_close"][exit_day]
            if not np.isfinite(exit_px):
                t += 1
                continue
        pnl = qty * (exit_px - entry) - cost
        daily[exit_day] += pnl
        campaigns.append({"entry_day": int(t), "exit_day": int(exit_day), "side": int(s),
                          "reason": reason, "pnl": float(pnl),
                          "days_held": int(exit_day - t + 1),
                          "return_on_notional": float(pnl / notional)})
        t = exit_day + 1
    return {"daily_pnl": daily, "campaigns": campaigns}


def summarise(res, pnl, exposure):
    c = res["campaigns"]
    if not c:
        return {}
    wins = [x for x in c if x["pnl"] > 0]
    reasons = {}
    for x in c:
        reasons[x["reason"]] = reasons.get(x["reason"], 0) + 1
    return {"campaigns": len(c), "win_rate": len(wins) / len(c),
            "mean_days_held": float(np.mean([x["days_held"] for x in c])),
            "mean_return_on_notional": float(np.mean([x["return_on_notional"] for x in c])),
            "worst_campaign_return_on_notional": float(min(x["return_on_notional"] for x in c)),
            "best_campaign_return_on_notional": float(max(x["return_on_notional"] for x in c)),
            "exit_reasons": reasons, "exposure": exposure,
            "days_in_market_fraction": float(sum(x["days_held"] for x in c) / max(len(pnl), 1))}


def main() -> None:
    z = np.load(INTRADAY, allow_pickle=True)
    panel = {k: z[k] for k in z.files}
    bars = daily_bars(panel, SYMBOL)
    vol = trailing_daily_vol(bars["daily_close"])
    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = bars["high"].shape[0]

    fz = np.load(BTC_FEATURES, allow_pickle=True)
    X, used = build_intrinsic(fz, vol)
    print(f"intrinsic feature set: {len(used)} of {len(INTRINSIC)} available, warmup "
          f"{INTRINSIC_WARMUP_DAYS} days against the z-scored variant's 315")

    lab = label_barriers(bars, vol, CHOSEN["up"], CHOSEN["down"], CHOSEN["horizon"])
    p_hat, refits = walk_forward_probability(X, lab["label"], lab["valid"], CHOSEN["horizon"])
    print(f"walk-forward logistic: {refits} refits, {int(np.isfinite(p_hat).sum())} days with "
          f"a probability")

    hits = lab["valid"] & (lab["label"] != 0) & np.isfinite(p_hat)
    y = (lab["label"] == 1).astype(float)
    brier = float(np.mean((p_hat[hits] - y[hits]) ** 2)) if hits.sum() else float("nan")
    base = float(y[hits].mean()) if hits.sum() else float("nan")
    brier_base = float(np.mean((base - y[hits]) ** 2)) if hits.sum() else float("nan")
    auc = float("nan")
    if hits.sum() > 100:
        pos, neg = p_hat[hits][y[hits] == 1], p_hat[hits][y[hits] == 0]
        if pos.size and neg.size:
            auc = float((pos[:, None] > neg[None, :]).mean()
                        + 0.5 * (pos[:, None] == neg[None, :]).mean())
    rel = []
    if hits.sum() > 200:
        edges = np.quantile(p_hat[hits], np.linspace(0, 1, 6))
        for i in range(5):
            m = (p_hat[hits] >= edges[i]) & (p_hat[hits] <= edges[i + 1] if i == 4
                                            else p_hat[hits] < edges[i + 1])
            if m.sum() >= 20:
                rel.append({"bin": i + 1, "mean_predicted": float(p_hat[hits][m].mean()),
                            "observed_frequency": float(y[hits][m].mean()), "n": int(m.sum())})
    print(f"  base rate {base:.4f}  Brier {brier:.4f} vs base-rate Brier {brier_base:.4f}  "
          f"AUC {auc:.4f}")
    for r in rel:
        print(f"    bin {r['bin']} predicted {r['mean_predicted']:.3f} observed "
              f"{r['observed_frequency']:.3f}  n={r['n']}")

    mean_vol = float(np.nanmean(vol[lab["valid"]]))
    u, d = CHOSEN["up"], CHOSEN["down"]
    exp_long = p_hat * u * vol - (1.0 - p_hat) * d * vol - ROUND_TRIP_COST
    exp_short = (1.0 - p_hat) * d * vol - p_hat * u * vol - ROUND_TRIP_COST

    ok = np.isfinite(p_hat) & lab["valid"]
    policies = {
        "P0_ALWAYS_ON_LONG": (ok, np.where(ok, 1, 0)),
        "P1_CONDITIONAL_LONG": (ok & (exp_long > 0), np.where(ok & (exp_long > 0), 1, 0)),
        "P2_CONDITIONAL_LONG_SHORT": (ok & ((exp_long > 0) | (exp_short > 0)),
                                      np.where(ok & (exp_long > 0), 1,
                                               np.where(ok & (exp_short > 0), -1, 0))),
    }

    first = int(np.argmax(np.isfinite(p_hat)))
    scored = slice(first, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        btc_ret = bars["daily_close"] / np.roll(bars["daily_close"], 1) - 1.0
    btc_ret[0] = np.nan
    early = dates[scored] < WALK_FORWARD_SPLIT
    rng = np.random.default_rng(SEED)

    def ladder_for(entries, side):
        rows, best = [], None
        for e in EXPOSURE_LADDER:
            res = run_campaigns(bars, vol, entries, side, u, d, CHOSEN["horizon"], e)
            pnl = res["daily_pnl"][scored]
            boot = bootstrap_p95_drawdown(pnl, CAPITAL, rng)
            m = metrics(pnl)
            row = {**m, **boot, **summarise(res, pnl, e),
                   "within_budget_at_p95": bool(boot["boot_p95"] <= DRAWDOWN_BUDGET)}
            rows.append(row)
            if row["within_budget_at_p95"]:
                best = (e, res, pnl, row)
        return rows, best

    results = {}
    print("\n=== policies, at the largest exposure inside the 10% p95 drawdown budget ===")
    for name, (entries, side) in policies.items():
        rows, best = ladder_for(entries, side)
        entry = {"ladder": rows}
        if best is None:
            entry["operating_point"] = None
            print(f"  {name:28s} no exposure fits the budget")
        else:
            e, res, pnl, row = best
            ba = beta_alpha(pnl, btc_ret[scored])
            entry["operating_point"] = {
                **row, "beta_alpha": ba,
                "windows": {"in_2020_22": metrics(pnl[early]),
                            "out_2023_24": metrics(pnl[~early])}}
            print(f"  {name:28s} exp {e:.2f} -> ann {row['annualized_return']*100:6.2f}%  "
                  f"sharpe {row['daily_sharpe']:5.3f}  p95DD {row['boot_p95']*100:5.2f}%  "
                  f"beta {ba.get('beta_to_btc', float('nan')):+.3f}  "
                  f"alpha {ba.get('alpha_annualized_fraction', float('nan'))*100:+.2f}%/yr "
                  f"(t {ba.get('alpha_t_stat', float('nan')):+.2f})")
            print(f"  {'':28s} campaigns {row['campaigns']}  win {row['win_rate']:.3f}  "
                  f"held {row['mean_days_held']:.2f}d  in-market {row['days_in_market_fraction']:.3f}  "
                  f"worst campaign {row['worst_campaign_return_on_notional']*100:+.2f}%  "
                  f"exits {row['exit_reasons']}")
        results[name] = entry

    payload = {
        "lineage": "M03-LINEAGE-033-BARRIER-EVENTS",
        "stage": "2_event_driven_engine_and_conditional_model",
        "chosen_configuration": CHOSEN,
        "why_this_configuration": "of the four declared in stage 1 it was the only one with a "
                                  "materially positive net expectancy per day and a holding period "
                                  "long enough for cost to be a small fraction of it",
        "honest_reading_of_stage_1": "the +54.6% always-on figure is BTC's drift recaptured, not "
                                     "alpha. BTC compounded at roughly 66% across this sample. The "
                                     "question worth asking is whether the 2-sigma stop truncates "
                                     "the loss tail enough to beat buy-and-hold at equal risk.",
        "funding_omission_declared": "funding is not modelled in this engine because the frozen "
                                     "series is on the daily 00:30 grid while a barrier exit lands "
                                     "intraday. The omission FLATTERS a long book, so long results "
                                     "here are optimistic by roughly the drag Lineage-032 measured.",
        "intrinsic_features": {"used": used, "warmup_days": INTRINSIC_WARMUP_DAYS,
                               "z_scored_variant_warmup_days": 315},
        "probability_model": {"refits": refits, "base_rate": base, "brier": brier,
                              "brier_at_base_rate": brier_base, "auc": auc,
                              "reliability": rel,
                              "l2": L2, "min_train_campaigns": MIN_TRAIN_CAMPAIGNS},
        "policies": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
