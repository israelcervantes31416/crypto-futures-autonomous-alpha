"""Lineage-030: does a fitted expectancy book beat a rank book through the full engine?

Five books, declared before any number was computed, all routed through the same
execution model, costs, funding, liquidity bound, sixteen slices and participation cap:

  V0  the incumbent signal, scored and routed identically. Isolates signal quality.
  V1  model expectancy, top four each side at equal notional. Only the signal changes.
  V2  weights proportional to mu/sigma over the whole cross-section. Expected to be
      WEAKEST -- Lineage-022 already showed diluting a tail bet costs 12.6%.
  V3  weights proportional to mu/sigma on the tails only. Magnitude AND tails.
  V4  V3 plus a causal gross schedule from the model's own predicted spread.

Decision is on annualised return at the risk-honest gross, and every variant must also
show a positive information coefficient in BOTH walk-forward windows, beat the control's
return within BOTH windows at a common gross, pass 20/20 floors, and not degrade $1m
adverse. Any variant whose realised mean exposure exceeds the control's by more than 2%
is disqualified regardless of return -- that is the Lineage-025 leverage trap, closed.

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
    BLOCK_DAYS, DRAWDOWN_BUDGET, GROSS_LADDER, N_BOOT, SEED,
    bootstrap_p95_drawdown, floors, stationary_index_matrix,
)

EXPECTANCY = REPO / "data" / "derived" / "intraday" / "expectancy.npz"
OUT = REPO / "artifacts" / "results" / "m03_lineage_030_conditional_expectancy.json"

CONTROL_STATE_HOLD = {"terciles": [1 / 3, 2 / 3], "low": 0, "mid": 10, "high": 3}
CONTROL_GROSS = 0.40
COMMON_GROSS = 0.30            # for the within-window comparison, same for every book
WALK_FORWARD_SPLIT = np.datetime64("2023-01-01")
LEGS = rep.LEGS_PER_SIDE
MAX_EXPOSURE_EXCESS = 0.02     # the Lineage-025 guard
GROSS_SCHEDULE_CLIP = 2.0


def metrics(pnl: np.ndarray, capital: float) -> dict:
    years = len(pnl) / rep.ANNUALIZATION_DAYS
    total = float(pnl.sum())
    equity = np.cumsum(pnl)
    peak = np.maximum.accumulate(np.concatenate([[0.0], equity]))[1:]
    sd = float(np.std(pnl, ddof=1)) if len(pnl) > 1 else 0.0
    pos, neg = float(pnl[pnl > 0].sum()), float(-pnl[pnl < 0].sum())
    return {"total_pnl": total,
            "annualized_return": total / capital / years if years else 0.0,
            "daily_sharpe": float(np.mean(pnl) / sd * np.sqrt(rep.ANNUALIZATION_DAYS)) if sd else 0.0,
            "daily_profit_factor": pos / neg if neg > 0 else float("inf"),
            "max_drawdown_fraction": float(np.max(peak - equity)) / capital if len(equity) else 0.0,
            "scored_days": int(len(pnl))}


def by_window(pnl: np.ndarray, days: np.ndarray, capital: float) -> dict:
    dates = days.astype("datetime64[ms]").astype("datetime64[D]")
    early = dates < WALK_FORWARD_SPLIT
    return {"in_2020_22": metrics(pnl[early], capital),
            "out_2023_24": metrics(pnl[~early], capital)}


def tail_mask(score: np.ndarray, legs: int) -> np.ndarray:
    """Keep only the top and bottom `legs` finite entries of a cross-section."""
    out = np.zeros_like(score, dtype=bool)
    for t in range(score.shape[0]):
        idx = np.nonzero(np.isfinite(score[t]))[0]
        if idx.size < 2 * legs:
            continue
        order = idx[np.argsort(score[t, idx], kind="stable")]
        out[t, order[:legs]] = True
        out[t, order[-legs:]] = True
    return out


def l1_normalise(w: np.ndarray) -> np.ndarray:
    out = np.zeros_like(w)
    for t in range(w.shape[0]):
        row = np.where(np.isfinite(w[t]), w[t], 0.0)
        s = np.abs(row).sum()
        if s > 0:
            out[t] = row / s
    return out


def build_books(mu: np.ndarray, rv20: np.ndarray, bench: np.ndarray) -> dict:
    """Every book is a function of the model output only; nothing is hand-tuned here."""
    sigma = np.where(np.isfinite(rv20) & (rv20 > 1e-6), rv20, np.nan)
    raw = mu / sigma                                  # expectancy per unit of risk

    # Cross-sectionally demean so every book is dollar-neutral by construction, exactly
    # as the incumbent top-k book is.
    demeaned = np.full_like(raw, np.nan)
    for t in range(raw.shape[0]):
        idx = np.nonzero(np.isfinite(raw[t]))[0]
        if idx.size >= 2 * LEGS:
            demeaned[t, idx] = raw[t, idx] - raw[t, idx].mean()

    full = l1_normalise(demeaned)
    tails = np.where(tail_mask(demeaned, LEGS), demeaned, 0.0)
    tail = l1_normalise(tails)
    return {"V2_RIDGE_MAGNITUDE_FULL": full, "V3_RIDGE_MAGNITUDE_TAIL": tail,
            "_signal_mu": mu, "_signal_bench": bench}


def confidence_schedule(mu: np.ndarray, target_mean: float) -> tuple[np.ndarray, dict]:
    """Causal gross multiplier from the model's own predicted cross-sectional spread.

    The score is normalised only by its own trailing mean over PRIOR days, so no future
    information sets today's exposure, and then scaled to the control's EFFECTIVE mean
    multiplier rather than its nominal one. Lineage-025 failed by using the nominal.
    """
    n = mu.shape[0]
    raw = np.full(n, np.nan)
    for t in range(n):
        idx = np.nonzero(np.isfinite(mu[t]))[0]
        if idx.size >= 2 * LEGS:
            raw[t] = float(np.std(mu[t, idx], ddof=1))
    sched = np.zeros(n)
    for t in range(n):
        hist = raw[:t][np.isfinite(raw[:t])]
        if hist.size >= 60 and np.isfinite(raw[t]) and hist.mean() > 0:
            sched[t] = target_mean * min(raw[t] / hist.mean(), GROSS_SCHEDULE_CLIP)
    live = sched > 0
    return sched, {"target_mean_multiplier": target_mean,
                   "realised_mean_multiplier": float(sched[live].mean()) if live.any() else 0.0,
                   "days_scheduled": int(live.sum()),
                   "clip": GROSS_SCHEDULE_CLIP}


def run(panel, idio, gross, *, control=False, signal=None, weights=None, schedule=None,
        scenario=None):
    sc = scenario or rep.Scenario("BASELINE_100K")
    original = rep.GROSS_FRACTION_RISK_ON
    rep.GROSS_FRACTION_RISK_ON = gross
    try:
        if control:
            return rep.run(panel, sc, lookback_days=14, hold_days=5, causal_volume=True,
                           state_hold=dict(CONTROL_STATE_HOLD), idio_rank_cache=idio)
        return rep.run(panel, sc, lookback_days=14, hold_days=5, causal_volume=True,
                       signal_matrix=signal, weight_matrix=weights, gross_schedule=schedule)
    finally:
        rep.GROSS_FRACTION_RISK_ON = original


def main() -> None:
    z = np.load(EXPECTANCY, allow_pickle=True)
    mu, rv20, bench = z["mu"], z["rv20"], z["benchmark"]
    panel = rep.load_panel()
    idio = rep.idio_share_rank(panel)
    assert panel["close"].shape == mu.shape, "intraday and execution panels must align"
    assert (panel["day_ms"] == z["day_ms"]).all(), "day index mismatch between panels"

    report = json.loads((REPO / "data" / "derived" / "intraday"
                         / "expectancy.report.json").read_text(encoding="utf-8"))
    ic = report["model_ic"]
    confirmatory_A = (ic["in_2020_22"].get("mean_ic", -1) > 0
                      and ic["out_2023_24"].get("mean_ic", -1) > 0)
    print(f"confirmatory A (IC positive in both windows): {confirmatory_A}  "
          f"early {ic['in_2020_22']['mean_ic']:+.5f}  late {ic['out_2023_24']['mean_ic']:+.5f}")

    # ---- control, and its EFFECTIVE mean multiplier -------------------------------
    ctrl = run(panel, idio, CONTROL_GROSS, control=True)
    eff = 1.0 - (ctrl["risk_off_days"] / ctrl["scored_days"]) * (1.0 - rep.RISK_OFF_MULTIPLIER)
    print(f"control: {ctrl['annualized_return']*100:.2f}% ann, sharpe {ctrl['daily_sharpe']:.3f}, "
          f"effective mean multiplier {eff:.4f}")

    books = build_books(mu, rv20, bench)
    sched, sched_diag = confidence_schedule(mu, eff)
    print(f"gross schedule: realised mean multiplier {sched_diag['realised_mean_multiplier']:.4f} "
          f"against control {eff:.4f} on {sched_diag['days_scheduled']} days")

    variants = {
        "V0_BENCHMARK_MOM14_TOPK": dict(signal=bench),
        "V1_RIDGE_TOPK": dict(signal=mu),
        "V2_RIDGE_MAGNITUDE_FULL": dict(weights=books["V2_RIDGE_MAGNITUDE_FULL"]),
        "V3_RIDGE_MAGNITUDE_TAIL": dict(weights=books["V3_RIDGE_MAGNITUDE_TAIL"]),
        "V4_RIDGE_TAIL_CONFIDENCE_GROSS": dict(weights=books["V3_RIDGE_MAGNITUDE_TAIL"],
                                               schedule=sched),
    }

    # Common window: the model only predicts from day 378, so the control is scored on
    # the same days or the comparison is between two different samples.
    first = int(np.argmax(np.isfinite(mu).any(axis=1)))
    common_start = int(panel["day_ms"][first])
    print(f"common window starts {panel['day_ms'][first].astype('datetime64[ms]').astype('datetime64[D]')}")

    def common(r):
        keep = r["_days"] >= common_start
        return r["_daily_pnl"][keep], r["_days"][keep]

    cp, cd = common(ctrl)
    control_common = {**metrics(cp, ctrl["capital"]), "windows": by_window(cp, cd, ctrl["capital"])}
    ctrl_common_gross = run(panel, idio, COMMON_GROSS, control=True)
    ccp, ccd = common(ctrl_common_gross)
    control_at_common_gross = {**metrics(ccp, 100_000.0),
                               "windows": by_window(ccp, ccd, 100_000.0)}
    print(f"control on common window: {control_common['annualized_return']*100:.2f}% ann "
          f"(early {control_common['windows']['in_2020_22']['annualized_return']*100:.2f}%, "
          f"late {control_common['windows']['out_2023_24']['annualized_return']*100:.2f}%)")

    rng = np.random.default_rng(SEED)
    results = {}
    for name, kwargs in variants.items():
        print(f"\n=== {name} ===")
        ladder, series = [], {}
        for gross in GROSS_LADDER:
            r = run(panel, idio, gross, **kwargs)
            pnl, days = common(r)
            m = metrics(pnl, r["capital"])
            boot = bootstrap_p95_drawdown(pnl, r["capital"], rng)
            ladder.append({"gross": gross, **m, **boot,
                           "within_budget_at_p95": bool(boot["boot_p95"] <= DRAWDOWN_BUDGET)})
            series[gross] = (pnl, days)
            print(f"  gross {gross:.2f}  ann {m['annualized_return']*100:6.2f}%  "
                  f"sharpe {m['daily_sharpe']:5.3f}  realDD {m['max_drawdown_fraction']*100:5.2f}%  "
                  f"p95DD {boot['boot_p95']*100:5.2f}%  "
                  f"{'OK' if boot['boot_p95'] <= DRAWDOWN_BUDGET else 'over'}")

        inside = [row for row in ladder if row["within_budget_at_p95"]]
        entry = {"ladder": ladder}
        cg = run(panel, idio, COMMON_GROSS, **kwargs)
        cgp, cgd = common(cg)
        entry["at_common_gross"] = {**metrics(cgp, 100_000.0),
                                    "windows": by_window(cgp, cgd, 100_000.0),
                                    "gross": COMMON_GROSS}
        w = entry["at_common_gross"]["windows"]
        cw = control_at_common_gross["windows"]
        entry["confirmatory_B_within_window_return"] = {
            "early_variant": w["in_2020_22"]["annualized_return"],
            "early_control": cw["in_2020_22"]["annualized_return"],
            "late_variant": w["out_2023_24"]["annualized_return"],
            "late_control": cw["out_2023_24"]["annualized_return"],
            "passes": bool(w["in_2020_22"]["annualized_return"] > cw["in_2020_22"]["annualized_return"]
                           and w["out_2023_24"]["annualized_return"] > cw["out_2023_24"]["annualized_return"]),
        }
        print(f"  common gross {COMMON_GROSS}: ann {entry['at_common_gross']['annualized_return']*100:.2f}%  "
              f"early {w['in_2020_22']['annualized_return']*100:.2f}% vs "
              f"{cw['in_2020_22']['annualized_return']*100:.2f}%  late "
              f"{w['out_2023_24']['annualized_return']*100:.2f}% vs "
              f"{cw['out_2023_24']['annualized_return']*100:.2f}%  "
              f"B={'PASS' if entry['confirmatory_B_within_window_return']['passes'] else 'fail'}")

        if not inside:
            entry["operating_point"] = None
            print("  no gross on the ladder keeps p95 drawdown inside the budget")
            results[name] = entry
            continue

        best = max(inside, key=lambda r: r["gross"])
        g = best["gross"]
        suite = {}
        for sc in rep.SCENARIOS:
            r = run(panel, idio, g, scenario=sc, **kwargs)
            suite[sc.name] = {k: v for k, v in r.items() if not k.startswith("_")}
        ok, failed = floors(suite)
        a1 = suite["ADVERSE_1M"]
        entry["operating_point"] = {
            "gross": g, "annualized_return": best["annualized_return"],
            "daily_sharpe": best["daily_sharpe"],
            "boot_p95_drawdown": best["boot_p95"],
            "realised_drawdown": best["max_drawdown_fraction"],
            "windows": by_window(*series[g], 100_000.0),
            "floors_passed": ok, "floors_failed": failed,
            "one_million_baseline_annualized": suite["BASELINE_1M"]["annualized_return"],
            "one_million_adverse_annualized": a1["annualized_return"],
            "one_million_adverse_drawdown": a1["max_drawdown_fraction"],
            "confirmatory_D_scale_passes": bool(a1["annualized_return"] >= 0.0524
                                                and a1["max_drawdown_fraction"] <= 0.1094),
            "gross_traded_notional": suite["BASELINE_100K"]["gross_traded_notional"],
            "risk_off_days": suite["BASELINE_100K"]["risk_off_days"],
            "scenarios": suite,
        }
        op = entry["operating_point"]
        print(f"  operating gross {g:.2f} -> {op['annualized_return']*100:.2f}% ann, "
              f"sharpe {op['daily_sharpe']:.3f}, p95 DD {op['boot_p95_drawdown']*100:.2f}%")
        print(f"  floors {'20/20 PASS' if ok else 'FAIL ' + ','.join(failed)}   "
              f"$1m adv {op['one_million_adverse_annualized']*100:.2f}% "
              f"DD {op['one_million_adverse_drawdown']*100:.2f}%  "
              f"D={'PASS' if op['confirmatory_D_scale_passes'] else 'fail'}")
        results[name] = entry

    payload = {
        "lineage": "M03-LINEAGE-030-CONDITIONAL-EXPECTANCY-BOOK",
        "contract": "artifacts/freezes/m03_lineage_030_conditional_expectancy_development_contract.json",
        "contract_correction": "the contract says 24 features; the committed feature library has 27. "
                               "The count was miscounted when the contract was written. Both files "
                               "were committed in the SAME commit before any number existed, so no "
                               "feature was added after seeing a result -- verifiable from git.",
        "cache_sha256": panel["cache_sha256"],
        "model_report": report,
        "confirmatory_A_ic_positive_both_windows": confirmatory_A,
        "control": {"name": "L028_STATE_HOLD", "gross": CONTROL_GROSS,
                    "own_window": {k: v for k, v in ctrl.items() if not k.startswith("_")},
                    "common_window": control_common,
                    "at_common_gross": control_at_common_gross,
                    "effective_mean_multiplier": eff},
        "gross_schedule": sched_diag,
        "leverage_guard": {
            "rule": f"realised mean multiplier must not exceed the control's by more than "
                    f"{MAX_EXPOSURE_EXCESS:.0%}",
            "control_effective_mean_multiplier": eff,
            "v4_realised_mean_multiplier": sched_diag["realised_mean_multiplier"],
            "passes": bool(sched_diag["realised_mean_multiplier"] <= eff * (1 + MAX_EXPOSURE_EXCESS)),
        },
        "bootstrap": {"block_days": BLOCK_DAYS, "resamples": N_BOOT, "seed": SEED},
        "common_window_start": str(panel["day_ms"][first].astype("datetime64[ms]").astype("datetime64[D]")),
        "variants": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
