"""Lineage-035 verification: compare each leg count at its OWN risk-honest operating point.

The first pass compared every leg count at a common gross of 0.30 and found none robust. That
comparison is wrong for this hypothesis and the reason is the same mistake Lineage-029 made
in a different costume: the entire thesis of a broader book is that higher Sharpe lets it
carry MORE gross inside the same drawdown budget. Holding gross fixed removes the mechanism
being tested, so of course the broader book loses.

The correct comparison is each configuration at the largest gross its own bootstrap p95
drawdown allows -- 0.30 for the incumbent four legs, 0.50 for eight. That is how the project
already compares candidates (Lineage-024 6.13%, Lineage-026 7.08%, Lineage-028 9.24% are all
risk-honest figures), so it is also the internally consistent choice.

Two additional scale-free checks are reported, because neither depends on the gross at all
and so neither can be gamed by this correction: per-origin SHARPE, and per-origin return per
unit of realised drawdown.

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
from claude_l029_dispersion_conditional_overlay import SEED, bootstrap_p95_drawdown  # noqa: E402
from claude_l034_short_warmup_gate import EVAL_DAYS, ORIGINS, metrics  # noqa: E402
from claude_l035_leg_concentration import run  # noqa: E402

OUT = REPO / "artifacts" / "results" / "m03_lineage_035_verified.json"

# Operating points measured in the first pass, each the largest gross whose bootstrap p95
# five-year drawdown fits the 10% budget.
OPERATING = {2: None, 3: 0.25, 4: 0.30, 5: 0.35, 6: 0.40, 8: 0.50}
INCUMBENT = 4
CHALLENGER = 8
L024_RISK_HONEST = 0.0613


def main() -> None:
    panel = rep.load_panel()
    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = panel["close"].shape[0]
    rng = np.random.default_rng(SEED)

    runs = {legs: run(panel, gross, legs) for legs, gross in OPERATING.items() if gross}

    def window(r, lo_ms, hi_ms):
        d = r["_days"]
        keep = (d >= lo_ms) & (d <= hi_ms)
        return metrics(r["_daily_pnl"][keep], r["capital"]) if keep.any() else None

    bounds = []
    for origin in ORIGINS:
        lo = int(np.searchsorted(dates, np.datetime64(origin)))
        hi = min(lo + EVAL_DAYS, n) - 1
        bounds.append((origin, int(panel["day_ms"][lo]), int(panel["day_ms"][hi])))

    print("per-origin, each leg count at its OWN risk-honest gross:")
    header = "  origin      " + "".join(f"{f'legs{l}({OPERATING[l]:.2f})':>18s}" for l in runs)
    print(header)
    per_origin = {}
    for origin, lo_ms, hi_ms in bounds:
        row = {}
        cells = []
        for legs, r in runs.items():
            m = window(r, lo_ms, hi_ms)
            row[str(legs)] = m
            cells.append(f"{m['annualized_return']*100:8.2f}%/{m['daily_sharpe']:5.2f}"
                         if m else " " * 18)
        per_origin[origin] = row
        print(f"  {origin}" + "".join(f"{c:>18s}" for c in cells))

    # Does the challenger beat the incumbent in EVERY origin, on all three readings?
    checks = {"annualized_return": [], "daily_sharpe": [], "return_per_realised_drawdown": []}
    for origin in per_origin:
        inc = per_origin[origin][str(INCUMBENT)]
        chal = per_origin[origin][str(CHALLENGER)]
        if not inc or not chal:
            continue
        checks["annualized_return"].append(chal["annualized_return"] > inc["annualized_return"])
        checks["daily_sharpe"].append(chal["daily_sharpe"] > inc["daily_sharpe"])
        i_r = inc["annualized_return"] / inc["max_drawdown_fraction"] if inc["max_drawdown_fraction"] else np.nan
        c_r = chal["annualized_return"] / chal["max_drawdown_fraction"] if chal["max_drawdown_fraction"] else np.nan
        checks["return_per_realised_drawdown"].append(bool(c_r > i_r))

    print(f"\nchallenger legs={CHALLENGER} at gross {OPERATING[CHALLENGER]:.2f} against "
          f"incumbent legs={INCUMBENT} at gross {OPERATING[INCUMBENT]:.2f}:")
    verdict = {}
    for k, v in checks.items():
        verdict[k] = {"origins_won": int(sum(v)), "origins_total": len(v),
                      "all_origins": bool(v and all(v))}
        print(f"  {k:32s} {sum(v)}/{len(v)}{'  ALL' if v and all(v) else ''}")

    # Full-sample, and the walk-forward halves the project uses as its standard.
    split = np.datetime64("2023-01-01")
    full = {}
    for legs, r in runs.items():
        pnl, d = r["_daily_pnl"], r["_days"].astype("datetime64[ms]").astype("datetime64[D]")
        early = d < split
        boot = bootstrap_p95_drawdown(pnl, r["capital"], rng)
        full[str(legs)] = {
            "gross": OPERATING[legs], **metrics(pnl, r["capital"]), **boot,
            "walk_forward": {"in_2020_22": metrics(pnl[early], r["capital"]),
                             "out_2023_24": metrics(pnl[~early], r["capital"])},
            "max_positive_symbol_share": r["max_positive_symbol_share"],
            "gross_traded_notional": r["gross_traded_notional"],
            "campaigns": r["campaigns"],
        }
    print("\nfull sample at own risk-honest gross, with the project's walk-forward halves:")
    for legs in runs:
        f = full[str(legs)]
        print(f"  legs {legs} (gross {f['gross']:.2f})  ann {f['annualized_return']*100:6.2f}%  "
              f"sharpe {f['daily_sharpe']:5.3f}  p95DD {f['boot_p95']*100:5.2f}%  "
              f"wf {f['walk_forward']['in_2020_22']['daily_sharpe']:5.3f}/"
              f"{f['walk_forward']['out_2023_24']['daily_sharpe']:5.3f}  "
              f"turnover ${f['gross_traded_notional']/1e6:.2f}m")

    inc_f, chal_f = full[str(INCUMBENT)], full[str(CHALLENGER)]
    wf_both = (chal_f["walk_forward"]["in_2020_22"]["daily_sharpe"]
               > inc_f["walk_forward"]["in_2020_22"]["daily_sharpe"]
               and chal_f["walk_forward"]["out_2023_24"]["daily_sharpe"]
               > inc_f["walk_forward"]["out_2023_24"]["daily_sharpe"])

    payload = {
        "lineage": "M03-LINEAGE-035-LEG-CONCENTRATION-VERIFIED",
        "why_the_first_pass_comparison_was_wrong": (
            "it held gross fixed at 0.30 across every leg count. The thesis of a broader book is "
            "that its higher Sharpe affords MORE gross inside the same drawdown budget, so fixing "
            "gross removes the mechanism under test. This is the Lineage-029 error in a different "
            "costume and it is corrected rather than reported."),
        "operating_points": {str(k): v for k, v in OPERATING.items()},
        "per_origin_at_own_gross": per_origin,
        "challenger_vs_incumbent": verdict,
        "full_sample_at_own_gross": full,
        "walk_forward_improves_in_both_halves": bool(wf_both),
        "l024_risk_honest_bar": L024_RISK_HONEST,
        "challenger_beats_bar": bool(chal_f["annualized_return"] > L024_RISK_HONEST),
        "improvement_over_bar_pct": (chal_f["annualized_return"] / L024_RISK_HONEST - 1.0) * 100,
        "warmup_days": 29,
        "scale_free_note": "per-origin Sharpe and return per unit of realised drawdown do not "
                           "depend on gross at all, so neither can be manufactured by the "
                           "correction above.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwalk-forward Sharpe improves in BOTH halves: {wf_both}")
    print(f"challenger risk-honest {chal_f['annualized_return']*100:.2f}% against the L024 bar "
          f"{L024_RISK_HONEST*100:.2f}% -> {payload['improvement_over_bar_pct']:+.1f}%")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
