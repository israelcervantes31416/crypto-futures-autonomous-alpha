"""Lineage-040: the universe cap has never been varied, and it interacts with legs.

Two integers govern this book's universe. Lineage-035 examined one of them -- legs per side --
against a FIXED top-20 liquidity cap, and located a cliff at ten legs. The cap itself,
`POINT_IN_TIME_SIZE = 20`, was inherited from the frozen panel's construction and has never
been varied by anything in this project.

The reason that matters is arithmetic. From 2021 onward the frozen pool printed 37 to 40 names
a day and exactly 20 were used. So 17 to 20 majors, drawn from the same size-selected pool that
Lineage-039 just showed is a genuine size effect, were discarded every single day. And the two
integers interact directly: at N=20, eight legs already demand 16 of 20 names, which is exactly
why ten legs failed. At N=25 eight legs demand 16 of 25 and nine or ten become structurally
available for the first time.

This is forward-relevant rather than historical. The cap binds forward too -- 33 of the forty
still print post-seal and 20 are used -- so a gain here reaches the operating candidate
immediately, with zero warmup cost.

Contract: artifacts/freezes/m03_lineage_040_universe_cap_and_legs_development_contract.json,
committed before this file computed anything. It also carries a correction to the previous
round's claim that the forward design margin improves; it does not, it equals the post-2020
regime, because the 18.17 average was dragged by 2020 alone.

The reproduction gate runs FIRST and is mandatory. Varying N means rebuilding membership from
the pool by liquidity rank, so if the rebuilt N=20 does not match the frozen array then every
cell measures rule mismatch rather than N and the comparison is void. That is the one way this
design could fail silently, so it is checked before anything else is reported.

Reads only TRAIN. No sealed split, no credentials, no network.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))
import claude_l021_independent_replay as rep  # noqa: E402
from claude_l029_dispersion_conditional_overlay import (  # noqa: E402
    DRAWDOWN_BUDGET, SEED, bootstrap_p95_drawdown, floors,
)
from claude_l034_short_warmup_gate import EVAL_DAYS, ORIGINS, metrics  # noqa: E402
from claude_l035_leg_concentration import run as run_l035  # noqa: E402
from runtime import marketdata  # noqa: E402

CONTRACT = REPO / "artifacts" / "freezes" / "m03_lineage_040_universe_cap_and_legs_development_contract.json"
OUT = REPO / "artifacts" / "results" / "m03_lineage_040_universe_cap_and_legs.json"

GROSS_LADDER = [0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60, 0.70]
CAPS = [20, 25, 30]
LEG_COUNTS = [8, 9, 10]
CONTROL_LEGS, CONTROL_GROSS = 8, 0.50
WALK_FORWARD_SPLIT = np.datetime64("2023-01-01")

REPRODUCTION_MIN_AGREEMENT = 0.93
REPRODUCTION_MIN_JACCARD = 0.85


def floor_suite(panel, gross, legs) -> tuple[bool, list[str], dict]:
    """The twenty frozen floors, which need the whole scenario suite rather than one run.

    Evaluated only on cells that already clear the cheaper origin and walk-forward criteria.
    That is an efficiency, not a relaxation: the criterion declared in the contract is
    unchanged, and a cell that fails the cheap clauses could not be promoted regardless of
    its floors.
    """
    suite = {}
    for sc in rep.SCENARIOS:
        rr = run_l035(panel, gross, legs, scenario=sc)
        suite[sc.name] = {k: v for k, v in rr.items() if not k.startswith("_")}
    ok, failed = floors(suite)
    return ok, failed, suite


def _halves(r) -> dict:
    d = r["_days"].astype("datetime64[ms]").astype("datetime64[D]")
    early = d < WALK_FORWARD_SPLIT
    return {"in_2020_22": metrics(r["_daily_pnl"][early], r["capital"]),
            "out_2023_24": metrics(r["_daily_pnl"][~early], r["capital"])}


def operating(panel, legs, rng):
    """Highest gross whose p95 bootstrap drawdown fits the budget. The project's rule."""
    ladder = []
    for gross in GROSS_LADDER:
        r = run_l035(panel, gross, legs)
        b = bootstrap_p95_drawdown(r["_daily_pnl"], r["capital"], rng)
        m = metrics(r["_daily_pnl"], r["capital"])
        ladder.append({"gross": gross, **m, **b,
                       "within_budget_at_p95": bool(b["boot_p95"] <= DRAWDOWN_BUDGET)})
    inside = [x for x in ladder if x["within_budget_at_p95"]]
    if not inside:
        return None, None, ladder
    best = max(inside, key=lambda x: x["gross"])
    return best, run_l035(panel, best["gross"], legs), ladder


def main() -> None:
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    print(f"contract {contract['lineage']} declared {contract['declared_at_utc']}")

    panel = rep.load_panel()
    frozen_member = panel["membership"]
    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = len(dates)
    rng = np.random.default_rng(SEED)

    # ---- mandatory reproduction gate, before anything else is reported -------------
    rebuilt20 = marketdata.point_in_time_membership(panel["quote_volume"], panel["day_ms"], size=20)
    printed = np.isfinite(panel["quote_volume"]) & (panel["quote_volume"] > 0)
    rebuilt20 = rebuilt20 & printed
    agreement = float((rebuilt20 == frozen_member).mean())
    jaccard = float((rebuilt20 & frozen_member).sum() / max((rebuilt20 | frozen_member).sum(), 1))
    gate_passed = agreement >= REPRODUCTION_MIN_AGREEMENT and jaccard >= REPRODUCTION_MIN_JACCARD
    print(f"\nreproduction gate: agreement {agreement:.4f} (need >= {REPRODUCTION_MIN_AGREEMENT}), "
          f"jaccard {jaccard:.4f} (need >= {REPRODUCTION_MIN_JACCARD}) -> "
          f"{'PASS' if gate_passed else 'FAIL'}")
    if not gate_passed:
        payload = {
            "lineage": contract["lineage"],
            "reproduction_gate": {"agreement": agreement, "jaccard": jaccard, "passed": False},
            "verdict": "VOID_REPRODUCTION_GATE_FAILED",
            "note": "the rebuilt N=20 membership does not match the frozen array, so any cell "
                    "difference would measure rule mismatch rather than the cap. No conclusion "
                    "about N is drawn, exactly as the contract requires.",
        }
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
        print("VOID: drawing no conclusion about the cap. Wrote the failure.")
        return

    # ---- control: the operating candidate on the FROZEN array ----------------------
    print(f"\ncontrol: frozen membership, legs {CONTROL_LEGS}, its own risk-honest gross")
    ctrl_best, ctrl_run, _ = operating(panel, CONTROL_LEGS, rng)
    ctrl_halves = _halves(ctrl_run)
    ctrl_floors_ok, ctrl_floors_failed, _ = floor_suite(panel, ctrl_best["gross"], CONTROL_LEGS)
    print(f"  floors: {'20/20 PASS' if ctrl_floors_ok else 'FAILED ' + ', '.join(ctrl_floors_failed)}")
    print(f"  gross {ctrl_best['gross']:.2f} -> {ctrl_best['annualized_return']*100:6.2f}%  "
          f"sharpe {ctrl_best['daily_sharpe']:5.3f}  p95DD {ctrl_best['boot_p95']*100:5.2f}%  "
          f"wf {ctrl_halves['in_2020_22']['daily_sharpe']:.3f}/"
          f"{ctrl_halves['out_2023_24']['daily_sharpe']:.3f}")

    bounds = []
    for origin in ORIGINS:
        lo = int(np.searchsorted(dates, np.datetime64(origin)))
        hi = min(lo + EVAL_DAYS, n) - 1
        bounds.append((origin, int(panel["day_ms"][lo]), int(panel["day_ms"][hi])))

    def window(r, lo_ms, hi_ms):
        d = r["_days"]
        k = (d >= lo_ms) & (d <= hi_ms)
        return metrics(r["_daily_pnl"][k], r["capital"]) if k.any() else None

    # ---- the surface ---------------------------------------------------------------
    print("\ncap x legs surface (each cell at its own risk-honest gross):")
    grid = {}
    for cap in CAPS:
        member = marketdata.point_in_time_membership(
            panel["quote_volume"], panel["day_ms"], size=cap) & printed
        cell_panel = dict(panel)
        cell_panel["membership"] = member
        names_per_day = float(member.sum(axis=1).mean())
        for legs in LEG_COUNTS:
            key = f"N{cap}_legs{legs}"
            best, r, ladder = operating(cell_panel, legs, rng)
            row = {"universe_cap": cap, "legs_per_side": legs,
                   "names_per_day": names_per_day,
                   "demand_ratio": float(2 * legs / names_per_day) if names_per_day else None,
                   "operating_point": best, "gross_ladder": ladder}
            if best:
                row["walk_forward"] = _halves(r)
                ret_wins = sharpe_wins = total = 0
                for origin, lo_ms, hi_ms in bounds:
                    a, b = window(ctrl_run, lo_ms, hi_ms), window(r, lo_ms, hi_ms)
                    if a and b:
                        total += 1
                        ret_wins += b["annualized_return"] > a["annualized_return"]
                        sharpe_wins += b["daily_sharpe"] > a["daily_sharpe"]
                row["origins_total"] = total
                row["origins_beating_control_return"] = int(ret_wins)
                row["origins_beating_control_sharpe"] = int(sharpe_wins)
                row["walk_forward_improves_both_halves"] = bool(
                    row["walk_forward"]["in_2020_22"]["daily_sharpe"]
                    > ctrl_halves["in_2020_22"]["daily_sharpe"]
                    and row["walk_forward"]["out_2023_24"]["daily_sharpe"]
                    > ctrl_halves["out_2023_24"]["daily_sharpe"])
                row["campaigns"] = int(r["campaigns"])
                cheap_clauses = bool(
                    ret_wins >= 3 and sharpe_wins >= 3
                    and row["walk_forward_improves_both_halves"])
                row["clears_origin_and_walk_forward_clauses"] = cheap_clauses
                if cheap_clauses:
                    ok, failed, suite = floor_suite(cell_panel, best["gross"], legs)
                    row["floors_pass"] = bool(ok)
                    row["floors_failed"] = list(failed)
                    row["one_million_baseline_annualized"] = suite["BASELINE_1M"]["annualized_return"]
                    row["one_million_adverse_annualized"] = suite["ADVERSE_1M"]["annualized_return"]
                    row["satisfies_C1"] = bool(ok)
                else:
                    row["floors_pass"] = None
                    row["floors_failed"] = None
                    row["satisfies_C1"] = False
                floor_note = ("not evaluated" if row["floors_pass"] is None
                              else "ok" if row["floors_pass"]
                              else f"FAIL({len(row['floors_failed'])})")
                print(f"  {key:12s} names/day {names_per_day:5.2f} ratio {row['demand_ratio']:.2f}  "
                      f"gross {best['gross']:.2f} -> {best['annualized_return']*100:6.2f}%  "
                      f"sharpe {best['daily_sharpe']:5.3f}  p95DD {best['boot_p95']*100:5.2f}%  "
                      f"wf {row['walk_forward']['in_2020_22']['daily_sharpe']:.3f}/"
                      f"{row['walk_forward']['out_2023_24']['daily_sharpe']:.3f}  "
                      f"orig r{ret_wins}/s{sharpe_wins} of {total}  "
                      f"floors {floor_note}  {'C1' if row['satisfies_C1'] else '--'}")
            else:
                print(f"  {key:12s} names/day {names_per_day:5.2f}  no gross fits the budget")
            row.pop("gross_ladder", None)
            grid[key] = row

    viable = {k: v for k, v in grid.items() if v["operating_point"]}
    promotable = [k for k, v in viable.items() if v.get("satisfies_C1")]
    best_key = (max(viable, key=lambda k: viable[k]["operating_point"]["annualized_return"])
                if viable else None)
    best_sharpe_key = (max(viable, key=lambda k: viable[k]["operating_point"]["daily_sharpe"])
                       if viable else None)

    payload = {
        "lineage": contract["lineage"],
        "contract": CONTRACT.relative_to(REPO).as_posix(),
        "question": contract["question"],
        "correction_carried": contract["correction_carried_into_this_contract"],
        "reproduction_gate": {"agreement": agreement, "jaccard": jaccard, "passed": True},
        "control": {"legs_per_side": CONTROL_LEGS, "operating_point": ctrl_best,
                    "walk_forward": ctrl_halves, "campaigns": int(ctrl_run["campaigns"]),
                    "names_per_day": float(frozen_member.sum(axis=1).mean()),
                    "floors_pass": bool(ctrl_floors_ok),
                    "floors_failed": list(ctrl_floors_failed)},
        "grid": grid,
        "criteria": {
            "C1_PROMOTION": {"cells_satisfying": promotable, "satisfied": bool(promotable)},
            "C3_NULL_inherited_pair_validated": not bool(promotable),
        },
        "best_cell_by_return": best_key,
        "best_cell_by_sharpe": best_sharpe_key,
        "declared_prediction_before_running": contract["declared_prediction_before_running"],
        "declared_limitations": contract["declared_limitations"],
        "multiple_testing_declared": contract["grid"]["multiple_testing_declared"],
        "verdict": ("PASS_PROMOTABLE" if promotable
                    else "NO_PASS_INHERITED_PAIR_VALIDATED"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")

    print(f"\nbest cell by return: {best_key}")
    print(f"best cell by Sharpe: {best_sharpe_key}")
    print(f"C1 promotable cells: {promotable or 'none'}")
    print(f"verdict: {payload['verdict']}")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
