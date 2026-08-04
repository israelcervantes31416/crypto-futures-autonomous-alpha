"""How much of the candidate's backtest economics is no longer tradeable?

`claude_frozen_universe_forward_survival.py` measured that seven of the frozen forty do not
trade on post-seal data: EOSUSDT, FTMUSDT, LUNAUSDT, MKRUSDT, SRMUSDT, WAVESUSDT, XEMUSDT.
The design margin survives -- 33 names all live at once beats TRAIN's 18.17 average, so eight
legs per side has *more* room forward than it had in sample.

But margin is not economics, and one of those names is uncomfortable. FTMUSDT was recorded as
the best contributing symbol of Lineage-024's baseline, and as one of exactly two names where
the flat spread charge was measured to UNDERCHARGE against real quoted books. So the project
has a reported number that leans on an instrument the bot cannot trade, and nobody has priced
how much.

Two measurements, and the difference between them is the point:

  NAIVE     sum the per-symbol PnL of the seven and subtract it. Wrong as a counterfactual,
            because removing a symbol re-ranks the cross-section, but it bounds the direct
            attribution and it is worth reporting as such.
  RESTRICTED re-run the candidate with those seven struck from membership, so the book
            actually re-ranks over the 33 survivors. This is the honest counterfactual for
            the question `what would this have earned if it could only trade what still
            exists?`

Declared before running, because both directions of bias are real and neither is dismissible:
the restricted run is survivorship-biased UPWARD (it only holds names that made it) and
biased DOWNWARD (it loses diversification that was genuinely available and genuinely paid).
It is not a better backtest. It is an estimate of forward-available economics, and that is
the only claim made for it.

Reads only TRAIN plus already-acquired post-seal data. No network, no credentials, no seal.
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
from claude_l035_leg_concentration import run as run_l035  # noqa: E402

SURVIVAL = REPO / "artifacts" / "results" / "m08_frozen_universe_forward_survival.json"
OUT = REPO / "artifacts" / "results" / "m08_delisted_name_exposure.json"

# The operating candidate exactly as PROJECT_STATE declares it.
LEGS, GROSS = 8, 0.50
GROSS_LADDER = [0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60]


def _totals(result, symbols):
    per = result["_symbol_daily_pnl"].sum(axis=0)
    return {str(s): float(v) for s, v in zip(symbols, per)}


def main() -> None:
    survival = json.loads(SURVIVAL.read_text(encoding="utf-8"))
    gone = sorted(row["symbol"] for row in survival["missing_detail"])
    print(f"names absent post-seal ({len(gone)}): {', '.join(gone)}")

    panel = rep.load_panel()
    symbols = [str(s) for s in panel["symbols"]]
    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = len(dates)
    rng = np.random.default_rng(SEED)

    print(f"\ncontrol: the operating candidate, legs {LEGS}, gross {GROSS:.2f}, full frozen forty")
    control = run_l035(panel, GROSS, LEGS)
    ctrl_metrics = metrics(control["_daily_pnl"], control["capital"])
    ctrl_boot = bootstrap_p95_drawdown(control["_daily_pnl"], control["capital"], rng)
    per_symbol = _totals(control, control["_symbols"])
    print(f"  {ctrl_metrics['annualized_return']*100:6.2f}%  sharpe {ctrl_metrics['daily_sharpe']:5.3f}"
          f"  p95DD {ctrl_boot['boot_p95']*100:5.2f}%  total ${control['total_pnl']:,.0f}")

    total = float(control["total_pnl"])
    positive_total = sum(v for v in per_symbol.values() if v > 0)
    gone_pnl = sum(per_symbol.get(s, 0.0) for s in gone)
    gone_positive = sum(max(per_symbol.get(s, 0.0), 0.0) for s in gone)
    naive = {
        "delisted_symbol_pnl": gone_pnl,
        "share_of_total_pnl": gone_pnl / total if total else None,
        "delisted_positive_pnl": gone_positive,
        "share_of_all_positive_symbol_pnl": gone_positive / positive_total if positive_total else None,
        "per_symbol": {s: per_symbol.get(s, 0.0) for s in gone},
        "caveat": "direct attribution only. Removing a symbol re-ranks the cross-section, so this "
                  "is a bound on the contribution, not the counterfactual.",
    }
    print("\nnaive attribution of the seven:")
    for s in gone:
        print(f"  {s:12s} ${per_symbol.get(s, 0.0):>12,.0f}")
    print(f"  {'TOTAL':12s} ${gone_pnl:>12,.0f}  "
          f"= {gone_pnl / total * 100:.1f}% of total PnL, "
          f"{gone_positive / positive_total * 100:.1f}% of all positive symbol PnL")

    # Restricted: the seven struck from membership, book re-ranks over the survivors.
    keep = np.array([s not in set(gone) for s in symbols])
    restricted_panel = dict(panel)
    restricted_panel["membership"] = panel["membership"] & keep[None, :]
    live_before = float(panel["membership"].sum(axis=1).mean())
    live_after = float(restricted_panel["membership"].sum(axis=1).mean())
    print(f"\nrestricted panel: {int(keep.sum())} names, live/day {live_before:.2f} -> {live_after:.2f}")

    print(f"\nrestricted run at the same gross {GROSS:.2f}:")
    restricted = run_l035(restricted_panel, GROSS, LEGS)
    res_metrics = metrics(restricted["_daily_pnl"], restricted["capital"])
    res_boot = bootstrap_p95_drawdown(restricted["_daily_pnl"], restricted["capital"], rng)
    print(f"  {res_metrics['annualized_return']*100:6.2f}%  sharpe {res_metrics['daily_sharpe']:5.3f}"
          f"  p95DD {res_boot['boot_p95']*100:5.2f}%  total ${restricted['total_pnl']:,.0f}")

    # And at its own risk-honest operating point, which is the comparison that matters.
    print("\nrestricted gross ladder (risk-honest point = highest gross with p95 DD <= budget):")
    ladder = []
    for gross in GROSS_LADDER:
        r = run_l035(restricted_panel, gross, LEGS)
        b = bootstrap_p95_drawdown(r["_daily_pnl"], r["capital"], rng)
        m = metrics(r["_daily_pnl"], r["capital"])
        row = {"gross": gross, **m, **b, "within_budget_at_p95": bool(b["boot_p95"] <= DRAWDOWN_BUDGET)}
        ladder.append(row)
        print(f"  gross {gross:.2f} -> {m['annualized_return']*100:6.2f}%  "
              f"sharpe {m['daily_sharpe']:5.3f}  p95DD {b['boot_p95']*100:5.2f}%  "
              f"{'ok' if row['within_budget_at_p95'] else 'over budget'}")
    inside = [x for x in ladder if x["within_budget_at_p95"]]
    honest = max(inside, key=lambda x: x["gross"]) if inside else None

    # Rolling origins, the standard this project adopted after a single window contaminated a result.
    bounds = []
    for origin in ORIGINS:
        lo = int(np.searchsorted(dates, np.datetime64(origin)))
        hi = min(lo + EVAL_DAYS, n) - 1
        bounds.append((origin, int(panel["day_ms"][lo]), int(panel["day_ms"][hi])))

    def window(r, lo_ms, hi_ms):
        d = r["_days"]
        k = (d >= lo_ms) & (d <= hi_ms)
        return metrics(r["_daily_pnl"][k], r["capital"]) if k.any() else None

    origins = []
    for origin, lo_ms, hi_ms in bounds:
        a, b = window(control, lo_ms, hi_ms), window(restricted, lo_ms, hi_ms)
        if a and b:
            origins.append({
                "origin": origin,
                "control_annualized": a["annualized_return"],
                "restricted_annualized": b["annualized_return"],
                "control_sharpe": a["daily_sharpe"],
                "restricted_sharpe": b["daily_sharpe"],
                "retention": b["annualized_return"] / a["annualized_return"]
                if a["annualized_return"] else None,
            })
    print("\nrolling origins, control vs restricted at the same gross:")
    for row in origins:
        rt = row["retention"]
        print(f"  {row['origin']}  {row['control_annualized']*100:6.2f}% -> "
              f"{row['restricted_annualized']*100:6.2f}%  "
              f"retention {rt*100:5.1f}%" if rt is not None else f"  {row['origin']}")

    retention_same_gross = (
        res_metrics["annualized_return"] / ctrl_metrics["annualized_return"]
        if ctrl_metrics["annualized_return"] else None
    )
    payload = {
        "test": "m08_delisted_name_exposure",
        "question": "how much of the operating candidate's TRAIN economics came from instruments "
                    "that no longer trade, and does it survive on the 33 names that still exist?",
        "delisted_names": gone,
        "candidate": {"legs_per_side": LEGS, "gross": GROSS, "lookback": 14, "hold": 5},
        "control": {**ctrl_metrics, **ctrl_boot, "total_pnl": total},
        "naive_attribution": naive,
        "restricted_same_gross": {**res_metrics, **res_boot, "total_pnl": float(restricted["total_pnl"])},
        "restricted_risk_honest_point": honest,
        "restricted_gross_ladder": ladder,
        "live_names_per_day": {"full": live_before, "restricted": live_after},
        "rolling_origins": origins,
        "retention_at_same_gross": retention_same_gross,
        "declared_bias_both_directions": (
            "the restricted run is survivorship-biased UPWARD because it only holds names that "
            "survived, and biased DOWNWARD because it loses diversification that was genuinely "
            "available and genuinely paid. It is not a better backtest; it is an estimate of "
            "forward-available economics and no other claim is made for it."
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")

    print(f"\nretention at the same gross: {retention_same_gross*100:.1f}%"
          if retention_same_gross else "")
    if honest:
        print(f"restricted risk-honest point: gross {honest['gross']:.2f} -> "
              f"{honest['annualized_return']*100:.2f}% (control {ctrl_metrics['annualized_return']*100:.2f}% "
              f"at gross {GROSS:.2f})")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
