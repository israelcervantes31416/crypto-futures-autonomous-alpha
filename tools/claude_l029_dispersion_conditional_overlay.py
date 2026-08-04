"""Lineage-029: is high market volatility toxic, or only toxic without dispersion?

The 28d/60%/0.25 overlay was fitted on Lineage-021, a book that traded every single
day. Lineages 026 and 028 then added a cross-sectional dispersion state that already
stands the book down 734 of 1826 days, and nobody re-examined the overlay in its
presence. On Lineage-024 it cost 6.3 points of annual return.

Four specifications, declared and committed before any number was computed, with
zero new free parameters:

  S0  control, the frozen unconditional overlay (Lineage-028)
  S1  risk-off applies only outside the top dispersion tercile
  S2  overlay deleted entirely
  S3  PLACEBO: risk-off applies only INSIDE the top dispersion tercile

Every alternative raises exposure, so raw return and raw drawdown must both rise.
The decision metric is therefore annual return at the risk-honest gross -- the
largest gross whose stationary-block-bootstrap p95 five-year drawdown stays inside
the 10% budget. That is the same rule the project already uses, and it is what makes
this a comparison of skill rather than of leverage.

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
OUT = REPO / "artifacts" / "results" / "m03_lineage_029_dispersion_conditional_overlay.json"

# --- everything below this line was fixed by the contract before the first run ----
LOOKBACK = 14
HOLD_BUDGET_DIVISOR = 5
STATE_HOLD = {"terciles": [1.0 / 3.0, 2.0 / 3.0], "low": 0, "mid": 10, "high": 3}
GROSS_LADDER = [0.25, 0.30, 0.35, 0.40, 0.50, 0.60]
DRAWDOWN_BUDGET = 0.10
BLOCK_DAYS = 20
N_BOOT = 20_000
SEED = 20260803
WALK_FORWARD_SPLIT = np.datetime64("2023-01-01")

SPECS = {
    "S0_UNCONDITIONAL_L028": dict(overlay=True, overlay_mode=rep.OVERLAY_UNCONDITIONAL,
                                  promotable=True, role="control"),
    "S1_SKIP_TOP_DISPERSION": dict(overlay=True, overlay_mode=rep.OVERLAY_SKIP_TOP_DISPERSION,
                                   promotable=True, role="candidate"),
    "S2_OVERLAY_REMOVED": dict(overlay=False, overlay_mode=rep.OVERLAY_UNCONDITIONAL,
                               promotable=True, role="candidate"),
    "S3_PLACEBO_ONLY_TOP_DISPERSION": dict(overlay=True,
                                           overlay_mode=rep.OVERLAY_ONLY_TOP_DISPERSION,
                                           promotable=False, role="placebo"),
}


def max_drawdown(pnl: np.ndarray, capital: float) -> float:
    equity = np.cumsum(pnl)
    peak = np.maximum.accumulate(np.concatenate([[0.0], equity]))[1:]
    return float(np.max(peak - equity)) / capital if len(equity) else 0.0


def stationary_index_matrix(n: int, block: int, rows: int, rng) -> np.ndarray:
    """Politis-Romano stationary bootstrap, one row per resample.

    Geometric block lengths, so clustered stress survives resampling -- which is the
    whole point when the statistic is a maximum drawdown. Vectorised across resamples
    because the scalar version costs forty minutes per lineage and this gets rerun.
    """
    p = 1.0 / block
    idx = np.empty((rows, n), dtype=np.int64)
    idx[:, 0] = rng.integers(0, n, size=rows)
    restart = rng.random((rows, n)) < p
    fresh = rng.integers(0, n, size=(rows, n))
    for k in range(1, n):
        idx[:, k] = np.where(restart[:, k], fresh[:, k], (idx[:, k - 1] + 1) % n)
    return idx


def bootstrap_p95_drawdown(pnl: np.ndarray, capital: float, rng, batch: int = 2000) -> dict:
    n = len(pnl)
    boots = np.empty(N_BOOT)
    done = 0
    while done < N_BOOT:
        rows = min(batch, N_BOOT - done)
        eq = np.cumsum(pnl[stationary_index_matrix(n, BLOCK_DAYS, rows, rng)], axis=1)
        peak = np.maximum.accumulate(np.concatenate([np.zeros((rows, 1)), eq], axis=1), axis=1)[:, 1:]
        boots[done:done + rows] = (peak - eq).max(axis=1) / capital
        done += rows
    p50, p95, p99 = (float(v) for v in np.percentile(boots, [50, 95, 99]))
    return {"boot_p50": p50, "boot_p95": p95, "boot_p99": p99,
            "prob_breach_budget": float((boots > DRAWDOWN_BUDGET).mean())}


def window_sharpe(pnl: np.ndarray, days: np.ndarray) -> dict:
    dates = days.astype("datetime64[ms]").astype("datetime64[D]")
    early = dates < WALK_FORWARD_SPLIT
    out = {}
    for label, mask in (("in_2020_22", early), ("out_2023_24", ~early)):
        seg = pnl[mask]
        sd = float(np.std(seg, ddof=1)) if len(seg) > 1 else 0.0
        out[label] = float(np.mean(seg) / sd * np.sqrt(rep.ANNUALIZATION_DAYS)) if sd > 0 else 0.0
        out[label + "_pnl"] = float(seg.sum())
    return out


def replay(panel, idio, sc, spec, gross):
    original = rep.GROSS_FRACTION_RISK_ON
    rep.GROSS_FRACTION_RISK_ON = gross
    try:
        return rep.run(panel, sc, lookback_days=LOOKBACK, hold_days=HOLD_BUDGET_DIVISOR,
                       state_hold=dict(STATE_HOLD), idio_rank_cache=idio, causal_volume=True,
                       overlay=spec["overlay"], overlay_mode=spec["overlay_mode"])
    finally:
        rep.GROSS_FRACTION_RISK_ON = original


def floors(res: dict) -> tuple[bool, list[str]]:
    """The twenty frozen floors, unmodified, evaluated at the specification's own gross."""
    b, a = res["BASELINE_100K"], res["ADVERSE_100K"]
    z, i = res["ZERO_FUNDING_100K"], res["INVERTED_ZERO_COST_100K"]
    d, h = res["DELAYED_SIGNAL_ONE_DAY_ADVERSE_100K"], res["HALF_EXECUTION_VOLUME_BASELINE_100K"]
    m1, a1 = res["BASELINE_1M"], res["ADVERSE_1M"]
    best_share = (b["total_pnl"] - b["leave_best_symbol_pnl"]) / b["total_pnl"]
    checks = {
        "baseline_annualized_return_minimum": b["annualized_return"] >= 0.05,
        "adverse_annualized_return_minimum": a["annualized_return"] >= 0.03,
        "baseline_daily_sharpe_minimum": b["daily_sharpe"] >= 0.80,
        "baseline_daily_profit_factor_minimum": b["daily_profit_factor"] >= 1.20,
        "maximum_drawdown_fraction": b["max_drawdown_fraction"] <= 0.10,
        "both_chronological_halves_positive": b["first_half_pnl"] > 0 and b["second_half_pnl"] > 0,
        "positive_years_minimum": b["positive_years"] >= 4,
        "positive_quarters_minimum": b["positive_quarters"] >= 12,
        "decision_campaigns_minimum": b["campaigns"] >= 1500,
        "leave_best_year_positive": b["leave_best_year_pnl"] > 0,
        "leave_best_symbol_positive": b["leave_best_symbol_pnl"] > 0,
        "maximum_positive_symbol_share": best_share <= 0.40,
        "zero_funding_retention_minimum": z["total_pnl"] / b["total_pnl"] >= 0.70,
        "signal_inversion_gross_negative": i["total_pnl"] < 0,
        "delayed_adverse_both_halves_positive": d["first_half_pnl"] > 0 and d["second_half_pnl"] > 0,
        "half_volume_positive_without_capacity_breach": h["total_pnl"] > 0 and h["capacity_breaches"] == 0,
        "minimum_adverse_margin_buffer": a["min_margin_buffer"] >= 10.0,
        "one_million_baseline_annualized_return_minimum": m1["annualized_return"] >= 0.05,
        "one_million_adverse_annualized_return_minimum": a1["annualized_return"] >= 0.03,
        "one_million_zero_capacity_breaches": m1["capacity_breaches"] == 0 and a1["capacity_breaches"] == 0,
    }
    return all(checks.values()), [k for k, v in checks.items() if not v]


def strip(r: dict) -> dict:
    return {k: v for k, v in r.items() if not k.startswith("_")}


def main() -> None:
    panel = rep.load_panel()
    idio = rep.idio_share_rank(panel)

    # How often does the conditioning actually bite? Pure bookkeeping, no economics.
    vol = rep.market_volatility_series(panel)
    hot = np.isfinite(vol) & (vol > rep.RISK_THRESHOLD_ANNUAL_VOL)
    top = np.isfinite(idio) & (idio >= rep.OVERLAY_DISPERSION_BOUNDARY)
    overlap = {
        "days_total": int(len(vol)),
        "days_high_volatility": int(hot.sum()),
        "days_top_dispersion": int(top.sum()),
        "days_high_volatility_and_top_dispersion": int((hot & top).sum()),
        "share_of_risk_off_days_released_by_S1": float((hot & top).sum() / hot.sum()) if hot.sum() else 0.0,
    }
    print("conditioning bookkeeping:", json.dumps(overlap))

    rng = np.random.default_rng(SEED)
    report = {}

    for name, spec in SPECS.items():
        print(f"\n=== {name} ({spec['role']}) ===")
        ladder = []
        series = {}
        for gross in GROSS_LADDER:
            r = replay(panel, idio, rep.Scenario("BASELINE_100K"), spec, gross)
            pnl = r["_daily_pnl"]
            boot = bootstrap_p95_drawdown(pnl, r["capital"], rng)
            row = {"gross": gross, "annualized_return": r["annualized_return"],
                   "daily_sharpe": r["daily_sharpe"],
                   "realised_drawdown": r["max_drawdown_fraction"],
                   "risk_off_days": r["risk_off_days"], **boot,
                   "within_budget_at_p95": bool(boot["boot_p95"] <= DRAWDOWN_BUDGET)}
            ladder.append(row)
            series[gross] = (pnl, r["_days"])
            print(f"  gross {gross:.2f}  ann {r['annualized_return']*100:6.2f}%  "
                  f"sharpe {r['daily_sharpe']:5.3f}  realDD {r['max_drawdown_fraction']*100:5.2f}%  "
                  f"p95DD {boot['boot_p95']*100:5.2f}%  {'OK' if boot['boot_p95'] <= DRAWDOWN_BUDGET else 'over'}")

        inside = [row for row in ladder if row["within_budget_at_p95"]]
        best = max(inside, key=lambda r: r["gross"]) if inside else None
        entry = {"role": spec["role"], "promotable": spec["promotable"], "ladder": ladder}

        if best is None:
            entry["operating_point"] = None
            print("  no gross on the ladder keeps p95 drawdown inside the budget")
            report[name] = entry
            continue

        g = best["gross"]
        pnl, days = series[g]
        wf = window_sharpe(pnl, days)
        suite = {}
        for sc in rep.SCENARIOS:
            r = replay(panel, idio, sc, spec, g)
            suite[sc.name] = strip(r)
        ok, failed = floors(suite)
        entry["operating_point"] = {
            "gross": g,
            "annualized_return": best["annualized_return"],
            "daily_sharpe": best["daily_sharpe"],
            "realised_drawdown": best["realised_drawdown"],
            "boot_p95_drawdown": best["boot_p95"],
            "walk_forward": wf,
            "floors_passed": ok,
            "floors_failed": failed,
            "one_million_baseline_annualized": suite["BASELINE_1M"]["annualized_return"],
            "one_million_adverse_annualized": suite["ADVERSE_1M"]["annualized_return"],
            "one_million_adverse_drawdown": suite["ADVERSE_1M"]["max_drawdown_fraction"],
            "scenarios": suite,
        }
        print(f"  operating gross {g:.2f} -> {best['annualized_return']*100:.2f}% ann, "
              f"sharpe {best['daily_sharpe']:.3f}, p95 DD {best['boot_p95']*100:.2f}%")
        print(f"  walk-forward sharpe  early {wf['in_2020_22']:.3f}  late {wf['out_2023_24']:.3f}")
        print(f"  floors {'20/20 PASS' if ok else 'FAIL ' + ','.join(failed)}")
        print(f"  $1m baseline {suite['BASELINE_1M']['annualized_return']*100:.2f}%  "
              f"$1m adverse {suite['ADVERSE_1M']['annualized_return']*100:.2f}%  "
              f"$1m adverse DD {suite['ADVERSE_1M']['max_drawdown_fraction']*100:.2f}%")
        report[name] = entry

    payload = {
        "lineage": "M03-LINEAGE-029-DISPERSION-CONDITIONAL-VOLATILITY-OVERLAY",
        "contract": "artifacts/freezes/m03_lineage_029_dispersion_conditional_overlay_development_contract.json",
        "cache_sha256": panel["cache_sha256"],
        "decision_rule": "largest gross with stationary-bootstrap p95 five-year drawdown <= 10%, "
                         "then walk-forward Sharpe must improve in BOTH windows, 20/20 floors must "
                         "pass, and $1m adverse must not be worse than Lineage-028",
        "bootstrap": {"block_days": BLOCK_DAYS, "resamples": N_BOOT, "seed": SEED},
        "conditioning_bookkeeping": overlap,
        "lineage_028_reference": {"risk_honest_gross": 0.40, "risk_honest_annualized": 0.0924,
                                  "walk_forward_sharpe": {"in_2020_22": 1.419, "out_2023_24": 1.720},
                                  "one_million_adverse_annualized": 0.0554,
                                  "one_million_adverse_drawdown": 0.1544},
        "specifications": report,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
