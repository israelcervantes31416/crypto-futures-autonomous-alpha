"""Lineage-038: is the frozen forty a better universe, or a hindsight-selected one?

Lineage-037 found that a volume-ranked top-N drawn from an 80-symbol pool is much worse than
the frozen panel's top-20: Sharpe 0.59 to 0.90 against 1.281. Composition dominates size.
That leaves a question this project has never asked, and it cuts at every candidate in it:

  is the frozen forty genuinely a better universe, or was it chosen with hindsight?

It was adopted by earlier sessions and the selection process is not recorded. If any of it was
informed by which names performed, then its superiority is partly survivorship and every
result built on it is inflated. That would be the most important honesty finding available.

There is a discriminating test, and it does not require knowing how the list was made. The
names the volume rank pulled in -- MATICUSDT, 1000SHIBUSDT, OPUSDT, APEUSDT, GALAUSDT -- are
all later-listed, higher-turnover, cycle-specific assets. The frozen forty are almost all
long-established perpetuals. So the competing explanation is ECONOMIC rather than statistical:
cross-sectional momentum may simply work better on established assets than on newly listed
speculative ones.

If that is right, then a CAUSAL RULE combining listing age with liquidity should recover the
frozen panel's economics from the wider pool, with no hand-picking at all. And a rule is
strictly better than a list: it is reproducible, it has no hindsight, and it can be applied
forward to names that do not exist yet.

  rule reproduces the frozen economics -> composition is EARNED, and the project gains a rule
  rule does not                        -> the frozen forty carries hindsight and must be said

Funding is zeroed uniformly and the frozen panel is re-run under the identical construction,
so the comparison is of universe rule against universe rule.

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

EXTENDED = REPO / "data" / "derived" / "intraday" / "train_15m_panel_extended.npz"
OUT = REPO / "artifacts" / "results" / "m03_lineage_038_universe_by_rule.json"

LOOKBACK, HOLD = 14, 5
WALK_FORWARD_SPLIT = np.datetime64("2023-01-01")
GROSS_LADDER = [0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60]
# Declared before running. Listing age in days a symbol must already have to be eligible.
MIN_HISTORY_LADDER = [0, 200, 400, 600]
UNIVERSE_SIZES = [20, 30]
LEG_COUNTS = [4, 8]
REFRESH_WINDOW = 30


def membership_by_rule(qv: np.ndarray, day_ms: np.ndarray, size: int,
                       min_history_days: int, window: int = REFRESH_WINDOW) -> np.ndarray:
    """Top `size` by trailing liquidity among symbols with `min_history_days` already behind.

    Both conditions are evaluated at each monthly refresh using only prior days, so a symbol
    cannot enter on the strength of history it does not yet have. min_history_days=0 reduces
    to the plain liquidity rule Lineage-037 used.
    """
    n_days, n_sym = qv.shape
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
        hist = qv[max(first - window, 0):first]
        if hist.shape[0] < 2:
            continue
        with np.errstate(invalid="ignore"):
            med = np.nanmedian(np.where(np.isfinite(hist), hist, np.nan), axis=0)
        aged = prior_days[first - 1] >= min_history_days
        have = np.isfinite(med) & (med > 0) & aged
        if not have.any():
            continue
        take = np.argsort(np.where(have, med, -np.inf))[::-1][:size]
        for j in take:
            if have[j]:
                out[rows, j] = True
        out[rows] &= has_data[rows]
    return out


def build(intraday: dict, agg: dict, member: np.ndarray) -> dict:
    n_days, n_sym = agg["close"].shape
    zeros2 = np.zeros((n_days, n_sym))
    sl = slice(EXEC_FIRST_BAR, EXEC_FIRST_BAR + N_SLICES)
    return {
        "day_ms": intraday["day_ms"], "symbols": intraday["symbols"],
        "membership": member & agg["live"] & np.isfinite(agg["close"]) & np.isfinite(agg["qv"]),
        "close": agg["close"].astype(np.float64), "high": agg["high"].astype(np.float64),
        "low": agg["low"].astype(np.float64), "quote_volume": agg["qv"].astype(np.float64),
        "execution_open": intraday["open"][:, :, sl].astype(np.float64),
        "execution_quote_volume": intraday["quote_volume"][:, :, sl].astype(np.float64),
        "funding_before": zeros2, "funding_during": np.zeros((n_days, n_sym, N_SLICES)),
        "funding_after": zeros2, "cache_sha256": "extended-panel-zero-funding",
    }


def operating(panel, legs, rng):
    ladder = []
    for gross in GROSS_LADDER:
        r = run(panel, gross, legs)
        b = bootstrap_p95_drawdown(r["_daily_pnl"], r["capital"], rng)
        ladder.append({"gross": gross, **metrics(r["_daily_pnl"], r["capital"]), **b,
                       "within_budget_at_p95": bool(b["boot_p95"] <= DRAWDOWN_BUDGET)})
    inside = [x for x in ladder if x["within_budget_at_p95"]]
    if not inside:
        return None, None
    best = max(inside, key=lambda x: x["gross"])
    return best, run(panel, best["gross"], legs)


def main() -> None:
    z = np.load(EXTENDED, allow_pickle=True)
    intraday = {k: z[k] for k in z.files}
    agg = daily_aggregates(intraday)
    esyms = [str(s) for s in intraday["symbols"]]
    dates = intraday["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = agg["close"].shape[0]
    rng = np.random.default_rng(SEED)

    # Control: the frozen forty under the same zero-funding construction, using the frozen
    # membership array itself, so it is the actual incumbent universe and not a rebuild.
    frozen = rep.load_panel()
    fsyms = [str(s) for s in frozen["symbols"]]
    fidx = [esyms.index(s) for s in fsyms]
    ctrl_member = np.zeros_like(agg["close"], dtype=bool)
    ctrl_member[:, fidx] = frozen["membership"]
    control_panel = build(intraday, agg, ctrl_member)
    print("control: frozen forty, frozen membership, zero funding, extended-panel bars")
    ctrl = {}
    for legs in LEG_COUNTS:
        best, r = operating(control_panel, legs, rng)
        ctrl[str(legs)] = {"operating_point": best}
        if best:
            d = r["_days"].astype("datetime64[ms]").astype("datetime64[D]")
            e = d < WALK_FORWARD_SPLIT
            ctrl[str(legs)]["walk_forward"] = {
                "in_2020_22": metrics(r["_daily_pnl"][e], r["capital"]),
                "out_2023_24": metrics(r["_daily_pnl"][~e], r["capital"])}
            ctrl[str(legs)]["_run"] = r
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

    print("\nrule-based universes on the 80-symbol pool (listing age + liquidity):")
    grid = {}
    for min_hist in MIN_HISTORY_LADDER:
        for N in UNIVERSE_SIZES:
            member = membership_by_rule(agg["qv"], intraday["day_ms"], N, min_hist)
            panel = build(intraday, agg, member)
            names_per_day = float(panel["membership"].sum(axis=1).mean())
            overlap_with_frozen = float(
                (panel["membership"][:, fidx] & frozen["membership"]).sum()
                / max(panel["membership"].sum(), 1))
            for legs in LEG_COUNTS:
                key = f"age{min_hist}_N{N}_legs{legs}"
                best, r = operating(panel, legs, rng)
                row = {"min_history_days": min_hist, "universe_size": N, "legs_per_side": legs,
                       "names_per_day": names_per_day,
                       "share_of_holdings_inside_the_frozen_forty": overlap_with_frozen,
                       "operating_point": best}
                if best:
                    d = r["_days"].astype("datetime64[ms]").astype("datetime64[D]")
                    e = d < WALK_FORWARD_SPLIT
                    row["walk_forward"] = {
                        "in_2020_22": metrics(r["_daily_pnl"][e], r["capital"]),
                        "out_2023_24": metrics(r["_daily_pnl"][~e], r["capital"])}
                    c = ctrl.get(str(legs), {}).get("_run")
                    if c is not None:
                        wins = []
                        for origin, lo_ms, hi_ms in bounds:
                            a = window(c, lo_ms, hi_ms)
                            b = window(r, lo_ms, hi_ms)
                            if a and b:
                                wins.append(b["annualized_return"] > a["annualized_return"])
                        row["origins_beating_frozen_control"] = int(sum(wins))
                        row["origins_total"] = len(wins)
                    print(f"  {key:22s} names/day {names_per_day:5.2f}  "
                          f"in-frozen {overlap_with_frozen:.3f}  gross {best['gross']:.2f} -> "
                          f"{best['annualized_return']*100:6.2f}%  "
                          f"sharpe {best['daily_sharpe']:5.3f}  "
                          f"p95DD {best['boot_p95']*100:5.2f}%  "
                          f"origins {row.get('origins_beating_frozen_control', '-')}"
                          f"/{row.get('origins_total', '-')}")
                else:
                    print(f"  {key:22s} no gross fits the budget")
                grid[key] = row

    for v in ctrl.values():
        v.pop("_run", None)

    ctrl8 = ctrl.get("8", {}).get("operating_point")
    viable = {k: v for k, v in grid.items() if v["operating_point"]}
    best_key = (max(viable, key=lambda k: viable[k]["operating_point"]["daily_sharpe"])
                if viable else None)
    recovered = bool(best_key and ctrl8 and
                     viable[best_key]["operating_point"]["daily_sharpe"] >= 0.90 * ctrl8["daily_sharpe"])

    payload = {
        "lineage": "M03-LINEAGE-038-UNIVERSE-BY-RULE",
        "question": "is the frozen forty a genuinely better universe, or hindsight-selected? A "
                    "causal rule combining listing age with liquidity discriminates.",
        "why_it_matters": "if the frozen forty carries hindsight then every candidate built on it "
                          "is inflated. If a rule reproduces it, composition is earned AND the "
                          "project gains something strictly better than a hand-picked list: a "
                          "reproducible rule with no hindsight that applies forward to names that "
                          "do not exist yet.",
        "control": ctrl,
        "min_history_ladder": MIN_HISTORY_LADDER,
        "universe_sizes": UNIVERSE_SIZES, "leg_counts": LEG_COUNTS,
        "grid": grid,
        "best_rule_key": best_key,
        "rule_recovers_control_within_10pct_sharpe": recovered,
        "funding": "zeroed uniformly; the control is the frozen membership array itself under the "
                   "identical construction, so this compares universe rule against universe rule",
        "declared_before_running": "the rule is age + liquidity only. No name list, no sector "
                                   "filter, no per-symbol judgement. Four age thresholds and two "
                                   "universe sizes, all reported.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    if best_key:
        print(f"\nbest rule: {best_key} at Sharpe "
              f"{viable[best_key]['operating_point']['daily_sharpe']:.3f}"
              f" against the frozen control's {ctrl8['daily_sharpe']:.3f}"
              if ctrl8 else "")
    print(f"rule recovers the control within 10% of Sharpe: {recovered}")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
