"""Lineage-039: is the frozen forty's advantage a SIZE effect?

Lineage-038 asked whether a causal rule can reproduce the frozen forty and answered no,
reaching 78 percent of the control's Sharpe. But look at what its rule ranked on:
trailing median quote volume, plus a listing-age floor. That is TURNOVER. And Lineage-037
had already measured the thing that makes turnover the wrong axis -- ranking by volume
pulled in MATICUSDT, 1000SHIBUSDT, OPUSDT, APEUSDT and GALAUSDT, and the verdict was
recorded as `volume is not quality`.

So the discriminator L038 never tried is SIZE, measured independently of activity. Two
causal proxies are available from the panel already in hand and neither has ever been
used as a universe criterion in this project:

  TICKET  quote volume / trade count -- mean notional per trade. Majors trade in large
          tickets; churned mid caps trade in small ones. Turnover cannot see this
          because a mid cap can match a major's dollar volume with ten times the trades.

  DEPTH   quote volume / mean |daily log return| -- inverse Amihud. Dollars that change
          hands per unit of price movement. This is size measured as resilience rather
          than as activity, and it is the direct formalisation of the L037 finding.

Contract: artifacts/freezes/m03_lineage_039_universe_size_proxy_development_contract.json,
committed before this file computed anything. Age 200d is inherited from L038 as a measured
fact and is not re-searched, so no free parameter is added on that axis.

Everything else is held identical to L038 -- same extended panel, same zero funding, same
control built from the frozen membership array itself, same gross ladder and drawdown
budget, same rolling origins. Only the ranking key moves.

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
    DRAWDOWN_BUDGET, SEED, bootstrap_p95_drawdown,
)
from claude_l034_short_warmup_gate import EVAL_DAYS, ORIGINS, metrics  # noqa: E402
from claude_intraday_features import daily_aggregates  # noqa: E402
from claude_l037_universe_scaling import EXEC_FIRST_BAR, N_SLICES, run  # noqa: E402
from claude_l038_universe_by_rule import build  # noqa: E402

EXTENDED = REPO / "data" / "derived" / "intraday" / "train_15m_panel_extended.npz"
CONTRACT = REPO / "artifacts" / "freezes" / "m03_lineage_039_universe_size_proxy_development_contract.json"
OUT = REPO / "artifacts" / "results" / "m03_lineage_039_universe_size_proxy.json"

WALK_FORWARD_SPLIT = np.datetime64("2023-01-01")
GROSS_LADDER = [0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60]
MIN_HISTORY_DAYS = 200          # inherited from Lineage-038, not re-searched
REFRESH_WINDOW = 30
UNIVERSE_SIZES = [20, 30]
LEG_COUNTS = [4, 8]
PROXIES = ["LIQ", "TICKET", "DEPTH", "SIZE"]

EXPLANATION_SHARPE_FRACTION = 0.95
EXPLANATION_MIN_OVERLAP = 0.75


def _rank(values: np.ndarray) -> np.ndarray:
    """Cross-sectional rank in [0, 1]; NaN stays NaN. Higher value -> higher rank."""
    out = np.full(values.shape, np.nan)
    ok = np.isfinite(values)
    if ok.sum() < 2:
        return out
    order = np.argsort(np.where(ok, values, -np.inf))
    ranks = np.empty(values.shape[0])
    ranks[order] = np.arange(values.shape[0], dtype=float)
    out[ok] = ranks[ok] / max(ok.sum() - 1, 1)
    return out


def _score(proxy: str, qv: np.ndarray, trades: np.ndarray, absret: np.ndarray) -> np.ndarray:
    """Rank key from a trailing window. All inputs are (window, symbols), causal by slicing."""
    with np.errstate(invalid="ignore", divide="ignore"):
        med_qv = np.nanmedian(np.where(np.isfinite(qv) & (qv > 0), qv, np.nan), axis=0)
        if proxy == "LIQ":
            return med_qv
        if proxy == "TICKET":
            ticket = np.where(
                np.isfinite(qv) & np.isfinite(trades) & (trades > 0), qv / trades, np.nan
            )
            return np.nanmedian(ticket, axis=0)
        if proxy == "DEPTH":
            mean_move = np.nanmean(np.where(np.isfinite(absret), absret, np.nan), axis=0)
            return np.where(
                np.isfinite(med_qv) & np.isfinite(mean_move) & (mean_move > 0),
                med_qv / mean_move,
                np.nan,
            )
        if proxy == "SIZE":
            ticket = np.where(
                np.isfinite(qv) & np.isfinite(trades) & (trades > 0), qv / trades, np.nan
            )
            ticket = np.nanmedian(ticket, axis=0)
            mean_move = np.nanmean(np.where(np.isfinite(absret), absret, np.nan), axis=0)
            depth = np.where(
                np.isfinite(med_qv) & np.isfinite(mean_move) & (mean_move > 0),
                med_qv / mean_move,
                np.nan,
            )
            both = _rank(ticket) + _rank(depth)
            return both / 2.0
    raise ValueError(proxy)


def membership_by_proxy(agg: dict, day_ms: np.ndarray, proxy: str, size: int,
                        min_history_days: int = MIN_HISTORY_DAYS,
                        window: int = REFRESH_WINDOW) -> np.ndarray:
    """Top `size` by `proxy` among symbols already carrying `min_history_days` of history.

    Structurally identical to Lineage-038's `membership_by_rule`; the only change is that
    the ranking key is pluggable. Both the key and the age test read strictly prior days,
    so a symbol can never enter on history it does not yet have.
    """
    qv, trades, close = agg["qv"], agg["trades"], agg["close"]
    n_days, n_sym = qv.shape
    with np.errstate(invalid="ignore", divide="ignore"):
        absret = np.abs(np.log(close[1:] / close[:-1]))
    absret = np.vstack([np.full((1, n_sym), np.nan), np.where(np.isfinite(absret), absret, np.nan)])

    out = np.zeros((n_days, n_sym), dtype=bool)
    months = day_ms.astype("datetime64[ms]").astype("datetime64[M]")
    has_data = np.isfinite(qv) & (qv > 0)
    prior_days = np.cumsum(has_data, axis=0)

    points = {int(np.nonzero(months == m)[0][0]) for m in np.unique(months)}
    points.add(min(window, n_days - 1))
    refresh = sorted(p for p in points if p > 0)
    for k, first in enumerate(refresh):
        stop = refresh[k + 1] if k + 1 < len(refresh) else n_days
        rows = np.arange(first, stop)
        lo = max(first - window, 0)
        if first - lo < 2:
            continue
        key = _score(proxy, qv[lo:first], trades[lo:first], absret[lo:first])
        aged = prior_days[first - 1] >= min_history_days
        have = np.isfinite(key) & aged
        if not have.any():
            continue
        take = np.argsort(np.where(have, key, -np.inf))[::-1][:size]
        for j in take:
            if have[j]:
                out[rows, j] = True
        out[rows] &= has_data[rows]
    return out


def operating(panel, legs, rng):
    ladder = []
    for gross in GROSS_LADDER:
        r = run(panel, gross, legs)
        b = bootstrap_p95_drawdown(r["_daily_pnl"], r["capital"], rng)
        ladder.append({"gross": gross, **metrics(r["_daily_pnl"], r["capital"]), **b,
                       "within_budget_at_p95": bool(b["boot_p95"] <= DRAWDOWN_BUDGET)})
    inside = [x for x in ladder if x["within_budget_at_p95"]]
    if not inside:
        return None, None, ladder
    best = max(inside, key=lambda x: x["gross"])
    return best, run(panel, best["gross"], legs), ladder


def _halves(r) -> dict:
    d = r["_days"].astype("datetime64[ms]").astype("datetime64[D]")
    early = d < WALK_FORWARD_SPLIT
    return {"in_2020_22": metrics(r["_daily_pnl"][early], r["capital"]),
            "out_2023_24": metrics(r["_daily_pnl"][~early], r["capital"])}


def main() -> None:
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    print(f"contract {contract['lineage']} declared {contract['declared_at_utc']}")

    z = np.load(EXTENDED, allow_pickle=True)
    intraday = {k: z[k] for k in z.files}
    agg = daily_aggregates(intraday)
    esyms = [str(s) for s in intraday["symbols"]]
    dates = intraday["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = agg["close"].shape[0]
    rng = np.random.default_rng(SEED)

    frozen = rep.load_panel()
    fsyms = [str(s) for s in frozen["symbols"]]
    fidx = [esyms.index(s) for s in fsyms]
    ctrl_member = np.zeros_like(agg["close"], dtype=bool)
    ctrl_member[:, fidx] = frozen["membership"]
    control_panel = build(intraday, agg, ctrl_member)

    print("\ncontrol: frozen forty, frozen membership, zero funding, extended-panel bars")
    ctrl, ctrl_runs = {}, {}
    for legs in LEG_COUNTS:
        best, r, _ = operating(control_panel, legs, rng)
        ctrl[str(legs)] = {"operating_point": best}
        if best:
            ctrl[str(legs)]["walk_forward"] = _halves(r)
            ctrl_runs[legs] = r
            print(f"  legs {legs}: gross {best['gross']:.2f} -> "
                  f"{best['annualized_return']*100:6.2f}%  sharpe {best['daily_sharpe']:5.3f}  "
                  f"p95DD {best['boot_p95']*100:5.2f}%")

    bounds = []
    for origin in ORIGINS:
        lo = int(np.searchsorted(dates, np.datetime64(origin)))
        hi = min(lo + EVAL_DAYS, n) - 1
        bounds.append((origin, int(intraday["day_ms"][lo]), int(intraday["day_ms"][hi])))

    def window(r, lo_ms, hi_ms):
        d = r["_days"]
        keep = (d >= lo_ms) & (d <= hi_ms)
        return metrics(r["_daily_pnl"][keep], r["capital"]) if keep.any() else None

    print(f"\nsize-proxy universes on the 80-symbol pool, age >= {MIN_HISTORY_DAYS}d:")
    grid = {}
    for proxy in PROXIES:
        for N in UNIVERSE_SIZES:
            member = membership_by_proxy(agg, intraday["day_ms"], proxy, N)
            panel = build(intraday, agg, member)
            names_per_day = float(panel["membership"].sum(axis=1).mean())
            held = panel["membership"].sum()
            overlap = float((panel["membership"][:, fidx] & frozen["membership"]).sum()
                            / max(held, 1))
            in_frozen_list = float(panel["membership"][:, fidx].sum() / max(held, 1))
            for legs in LEG_COUNTS:
                key = f"{proxy}_N{N}_legs{legs}"
                best, r, _ = operating(panel, legs, rng)
                row = {"proxy": proxy, "universe_size": N, "legs_per_side": legs,
                       "min_history_days": MIN_HISTORY_DAYS,
                       "names_per_day": names_per_day,
                       "share_of_holdings_inside_the_frozen_forty": overlap,
                       "share_of_holdings_in_the_frozen_name_list": in_frozen_list,
                       "operating_point": best}
                if best:
                    row["walk_forward"] = _halves(r)
                    c = ctrl_runs.get(legs)
                    if c is not None:
                        ret_wins, sharpe_wins, total = 0, 0, 0
                        for origin, lo_ms, hi_ms in bounds:
                            a, b = window(c, lo_ms, hi_ms), window(r, lo_ms, hi_ms)
                            if a and b:
                                total += 1
                                ret_wins += b["annualized_return"] > a["annualized_return"]
                                sharpe_wins += b["daily_sharpe"] > a["daily_sharpe"]
                        row["origins_total"] = total
                        row["origins_beating_control_return"] = int(ret_wins)
                        row["origins_beating_control_sharpe"] = int(sharpe_wins)
                        cw = ctrl[str(legs)]["walk_forward"]
                        row["walk_forward_improves_both_halves"] = bool(
                            row["walk_forward"]["in_2020_22"]["daily_sharpe"]
                            > cw["in_2020_22"]["daily_sharpe"]
                            and row["walk_forward"]["out_2023_24"]["daily_sharpe"]
                            > cw["out_2023_24"]["daily_sharpe"])
                        row["sharpe_fraction_of_control"] = float(
                            best["daily_sharpe"] / ctrl[str(legs)]["operating_point"]["daily_sharpe"]
                        ) if ctrl[str(legs)]["operating_point"]["daily_sharpe"] else None
                    print(f"  {key:20s} names/day {names_per_day:5.2f}  in-frozen {overlap:.3f}  "
                          f"gross {best['gross']:.2f} -> {best['annualized_return']*100:6.2f}%  "
                          f"sharpe {best['daily_sharpe']:5.3f} "
                          f"({row.get('sharpe_fraction_of_control', float('nan')):.2f}x ctrl)  "
                          f"p95DD {best['boot_p95']*100:5.2f}%  "
                          f"orig r{row.get('origins_beating_control_return','-')}"
                          f"/s{row.get('origins_beating_control_sharpe','-')}"
                          f" of {row.get('origins_total','-')}")
                else:
                    print(f"  {key:20s} no gross fits the drawdown budget")
                grid[key] = row

    viable = {k: v for k, v in grid.items() if v["operating_point"]}
    explains = [
        k for k, v in viable.items()
        if (v.get("sharpe_fraction_of_control") or 0) >= EXPLANATION_SHARPE_FRACTION
        and v["share_of_holdings_inside_the_frozen_forty"] >= EXPLANATION_MIN_OVERLAP
    ]
    improves = [
        k for k, v in viable.items()
        if v.get("origins_beating_control_return", 0) >= 3
        and v.get("origins_beating_control_sharpe", 0) >= 3
        and v.get("walk_forward_improves_both_halves", False)
    ]
    best_key = (max(viable, key=lambda k: viable[k]["operating_point"]["daily_sharpe"])
                if viable else None)
    by_proxy = {}
    for proxy in PROXIES:
        cells = {k: v for k, v in viable.items() if v["proxy"] == proxy}
        if cells:
            top = max(cells, key=lambda k: cells[k]["operating_point"]["daily_sharpe"])
            by_proxy[proxy] = {
                "best_cell": top,
                "daily_sharpe": cells[top]["operating_point"]["daily_sharpe"],
                "annualized_return": cells[top]["operating_point"]["annualized_return"],
                "sharpe_fraction_of_control": cells[top].get("sharpe_fraction_of_control"),
                "share_of_holdings_inside_the_frozen_forty":
                    cells[top]["share_of_holdings_inside_the_frozen_forty"],
            }

    payload = {
        "lineage": contract["lineage"],
        "contract": CONTRACT.relative_to(REPO).as_posix(),
        "question": contract["question"],
        "control": ctrl,
        "grid": grid,
        "best_by_proxy": by_proxy,
        "best_cell_overall": best_key,
        "criteria": {
            "C1_EXPLANATION": {
                "sharpe_fraction_threshold": EXPLANATION_SHARPE_FRACTION,
                "min_overlap_threshold": EXPLANATION_MIN_OVERLAP,
                "cells_satisfying": explains,
                "satisfied": bool(explains),
            },
            "C2_IMPROVEMENT": {"cells_satisfying": improves, "satisfied": bool(improves)},
            "C3_NULL_composition_remains_unexplained": not bool(explains),
        },
        "declared_prediction_before_running": contract["declared_prediction_before_running"],
        "declared_limitations": contract["declared_limitations"],
        "verdict": (
            "PASS_EXPLANATION_AND_IMPROVEMENT" if explains and improves
            else "PASS_EXPLANATION_ONLY" if explains
            else "NO_PASS_COMPOSITION_REMAINS_UNEXPLAINED"
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")

    print("\nbest cell per proxy:")
    for proxy, row in by_proxy.items():
        print(f"  {proxy:7s} {row['best_cell']:20s} sharpe {row['daily_sharpe']:5.3f} "
              f"({row['sharpe_fraction_of_control']:.3f}x control)  "
              f"return {row['annualized_return']*100:6.2f}%  "
              f"in-frozen {row['share_of_holdings_inside_the_frozen_forty']:.3f}")
    print(f"\nC1 explanation satisfied: {bool(explains)}  {explains}")
    print(f"C2 improvement satisfied:  {bool(improves)}  {improves}")
    print(f"verdict: {payload['verdict']}")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
