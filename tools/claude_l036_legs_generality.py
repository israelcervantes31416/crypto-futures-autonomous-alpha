"""Is the Lineage-035 leg effect general, or specific to Lineage-024?

L035 raised risk-honest return 22% by taking eight legs per side instead of four, at LOWER
drawdown. If that is diversification it should lift the state-dependent candidates too,
because nothing about the dispersion gate or the state-hold table interacts with how many
names are held. If it lifts only L024 then it is something specific to that configuration
and the L035 result deserves less confidence.

Both readings are useful, which is why this is worth one cheap run:

  it generalises   -> the mechanism is diversification, the benchmark itself improves, and
                      the larger-universe extension now downloading is the right next step
  it does not      -> L035 is narrower than it looks and should be held more loosely

L026 and L028 are NOT live-eligible -- they need 281 days -- so nothing here changes what
the runtime operates today. It changes the ceiling, and it tests the mechanism.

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
from claude_l034_short_warmup_gate import EVAL_DAYS, ORIGINS, metrics  # noqa: E402

OUT = REPO / "artifacts" / "results" / "m03_lineage_036_legs_generality.json"

TERCILES = {"terciles": [1.0 / 3.0, 2.0 / 3.0]}
LEG_LADDER = [4, 6, 8, 9]
WALK_FORWARD_SPLIT = np.datetime64("2023-01-01")

# The three books, each at the configuration its own lineage froze, with legs as the only
# thing that varies. Published risk-honest results at four legs are the reference.
BOOKS = {
    "L024_HORIZON_RIDGE": {"kwargs": {}, "published_at_4_legs": 0.0613, "warmup": 49},
    "L026_DISPERSION_GATE": {"kwargs": {"idio_gate": 0.20}, "published_at_4_legs": 0.0708,
                             "warmup": 281},
    "L028_STATE_HOLD": {"kwargs": {"state_hold": {**TERCILES, "low": 0, "mid": 10, "high": 3}},
                        "published_at_4_legs": 0.0924, "warmup": 281},
}


def run(panel, gross, legs, extra, idio, scenario=None):
    sc = scenario or rep.Scenario("BASELINE_100K")
    g0, l0, m0 = (rep.GROSS_FRACTION_RISK_ON, rep.LEGS_PER_SIDE, rep.MINIMUM_ELIGIBLE_SYMBOLS)
    rep.GROSS_FRACTION_RISK_ON = gross
    rep.LEGS_PER_SIDE = legs
    rep.MINIMUM_ELIGIBLE_SYMBOLS = 2 * legs
    try:
        kw = dict(lookback_days=14, hold_days=5, causal_volume=True, **extra)
        if "idio_gate" in kw or "state_hold" in kw:
            kw["idio_rank_cache"] = idio
        return rep.run(panel, sc, **kw)
    finally:
        rep.GROSS_FRACTION_RISK_ON, rep.LEGS_PER_SIDE, rep.MINIMUM_ELIGIBLE_SYMBOLS = g0, l0, m0


def main() -> None:
    panel = rep.load_panel()
    idio = rep.idio_share_rank(panel)
    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = panel["close"].shape[0]
    rng = np.random.default_rng(SEED)

    bounds = []
    for origin in ORIGINS:
        lo = int(np.searchsorted(dates, np.datetime64(origin)))
        hi = min(lo + EVAL_DAYS, n) - 1
        bounds.append((origin, int(panel["day_ms"][lo]), int(panel["day_ms"][hi])))

    def window(r, lo_ms, hi_ms):
        d = r["_days"]
        keep = (d >= lo_ms) & (d <= hi_ms)
        return metrics(r["_daily_pnl"][keep], r["capital"]) if keep.any() else None

    report = {}
    for book, spec in BOOKS.items():
        print(f"\n=== {book} (published at 4 legs: "
              f"{spec['published_at_4_legs']*100:.2f}%, warmup {spec['warmup']}d) ===")
        rows, runs_at_best = {}, {}
        for legs in LEG_LADDER:
            ladder = []
            for gross in GROSS_LADDER + [0.60]:
                r = run(panel, gross, legs, spec["kwargs"], idio)
                b = bootstrap_p95_drawdown(r["_daily_pnl"], r["capital"], rng)
                ladder.append({"gross": gross, **metrics(r["_daily_pnl"], r["capital"]), **b,
                               "within_budget_at_p95": bool(b["boot_p95"] <= DRAWDOWN_BUDGET)})
            inside = [x for x in ladder if x["within_budget_at_p95"]]
            if not inside:
                rows[str(legs)] = {"legs": legs, "operating_point": None, "ladder": ladder}
                print(f"  legs {legs}: no gross fits the drawdown budget")
                continue
            best = max(inside, key=lambda x: x["gross"])
            r = run(panel, best["gross"], legs, spec["kwargs"], idio)
            runs_at_best[legs] = r
            suite = {}
            for sc in rep.SCENARIOS:
                rr = run(panel, best["gross"], legs, spec["kwargs"], idio, scenario=sc)
                suite[sc.name] = {k: v for k, v in rr.items() if not k.startswith("_")}
            ok, failed = floors(suite)
            d = r["_days"].astype("datetime64[ms]").astype("datetime64[D]")
            early = d < WALK_FORWARD_SPLIT
            rows[str(legs)] = {
                "legs": legs, "operating_point": {
                    **best, "floors_passed": ok, "floors_failed": failed,
                    "walk_forward": {
                        "in_2020_22": metrics(r["_daily_pnl"][early], r["capital"]),
                        "out_2023_24": metrics(r["_daily_pnl"][~early], r["capital"])},
                    "one_million_baseline": suite["BASELINE_1M"]["annualized_return"],
                    "one_million_adverse": suite["ADVERSE_1M"]["annualized_return"],
                    "campaigns": suite["BASELINE_100K"]["campaigns"]},
                "ladder": ladder}
            op = rows[str(legs)]["operating_point"]
            print(f"  legs {legs}: gross {best['gross']:.2f} -> "
                  f"{best['annualized_return']*100:6.2f}%  sharpe {best['daily_sharpe']:5.3f}  "
                  f"p95DD {best['boot_p95']*100:5.2f}%  "
                  f"wf {op['walk_forward']['in_2020_22']['daily_sharpe']:5.3f}/"
                  f"{op['walk_forward']['out_2023_24']['daily_sharpe']:5.3f}  "
                  f"floors {'20/20' if ok else 'FAIL:' + ','.join(failed)}  "
                  f"$1m adv {op['one_million_adverse']*100:5.2f}%")

        # Does the best leg count beat four in every rolling origin, each at its own gross?
        four = rows.get("4", {}).get("operating_point")
        viable = {int(k): v for k, v in rows.items()
                  if v["operating_point"] and v["operating_point"]["floors_passed"]}
        best_legs = (max(viable, key=lambda k: viable[k]["operating_point"]["annualized_return"])
                     if viable else None)
        origin_check = {}
        if best_legs and best_legs != 4 and 4 in runs_at_best and best_legs in runs_at_best:
            wins = []
            for origin, lo_ms, hi_ms in bounds:
                a = window(runs_at_best[4], lo_ms, hi_ms)
                b = window(runs_at_best[best_legs], lo_ms, hi_ms)
                if not a or not b:
                    continue
                wins.append(b["annualized_return"] > a["annualized_return"])
                origin_check[origin] = {"four": a, "best": b,
                                        "best_wins": bool(b["annualized_return"] > a["annualized_return"])}
            origin_check["all_origins"] = bool(wins and all(wins))
            origin_check["origins_won"] = int(sum(wins))
            print(f"  best viable leg count {best_legs}: beats four in "
                  f"{sum(wins)}/{len(wins)} origins"
                  f"{'  ALL' if wins and all(wins) else ''}")

        report[book] = {
            "published_at_4_legs": spec["published_at_4_legs"],
            "warmup_days": spec["warmup"],
            "by_legs": rows,
            "best_viable_legs": best_legs,
            "improvement_over_four_pct": (
                (viable[best_legs]["operating_point"]["annualized_return"]
                 / four["annualized_return"] - 1.0) * 100
                if best_legs and four else None),
            "origin_check": origin_check,
        }

    generalises = all(
        v["best_viable_legs"] not in (None, 4) and v["origin_check"].get("all_origins", False)
        for v in report.values())

    payload = {
        "question": "is the Lineage-035 leg effect general across books, or specific to L024",
        "cache_sha256": panel["cache_sha256"],
        "leg_ladder": LEG_LADDER,
        "books": report,
        "effect_generalises_across_all_books": bool(generalises),
        "note_on_live_eligibility": "L026 and L028 need 281 days of post-seal history and are NOT "
                                    "live-eligible. Nothing here changes what the runtime operates "
                                    "today; it changes the ceiling and it tests the mechanism.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\neffect generalises across all three books: {generalises}")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
