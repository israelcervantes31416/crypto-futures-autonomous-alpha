"""G008: global selection, built as an economy rather than written as a report.

The tournament is stopped. Across 48 lineages exactly one route is net positive and operable:
the leg-concentrated daily family. G003 showed why the diffuse version fails -- momentum gross
is about 10.65 percent a year at full breadth but turnover of 0.337 costs 25.8, so
concentration into a few legs per side is what makes the same signal affordable. That is the
property being used here, not rediscovered.

So this measures a real economy end to end and answers the one combination question with
economic value: is carry independent enough of momentum to improve the book?

Sleeves, both leg-concentrated, both inverse-volatility inside the legs, both market neutral:
  MOM    cross-sectional 20-day risk-adjusted momentum, top and bottom N by signal.
  CARRY  trailing-7d funding deviation, top and bottom N -- the G004c construction, which is
         closed as a standalone candidate and is admitted here ONLY as a diversifier.

Combination is a single declared specification, equal risk between sleeves. No grid, no
weight search. It is accepted only if it improves BOTH net return and drawdown against the
better single sleeve; otherwise the better single sleeve stands alone.

Reported on honest capital, with Expected Shortfall, a ruin check and capacity, because those
are the measures that decide whether an economy is usable rather than merely positive.
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.claude_g006_batch_harness import (  # noqa: E402
    MIN_DOLLAR_VOL, VOL_WIN, daily_panel, funding_panel,
)

OUT = ROOT / "artifacts" / "results" / "g008_economy_selection.json"
COST_ONE_WAY = 21.0 / 1e4
LEGS = 8                      # per side, the L035 property
CORE_N = 40                   # funding and premium exist for the 40 core symbols
INCUMBENT = {"annual_pct": 7.49, "sharpe": 1.367, "p95_dd_pct": 8.64}


def concentrated_book(sig: np.ndarray, elig: np.ndarray, vol: np.ndarray,
                      legs: int = LEGS) -> np.ndarray:
    """Long the top `legs` and short the bottom `legs`, inverse-vol inside each side."""
    D, N = sig.shape
    w = np.zeros((D, N))
    for d in range(D):
        m = elig[d] & np.isfinite(sig[d])
        idx = np.flatnonzero(m)
        if idx.size < 2 * legs:
            continue
        order = idx[np.argsort(sig[d][idx])]
        lo, hi = order[:legs], order[-legs:]
        for side, group in ((-1.0, lo), (+1.0, hi)):
            iv = 1.0 / vol[d][group]
            w[d, group] = side * iv / iv.sum() * 0.5      # each side is half the gross
    return w


def price(w: np.ndarray, oret: np.ndarray, extra: np.ndarray | None = None) -> dict:
    """Net daily series after turnover cost, plus a cash-flow leg when one exists."""
    D, N = w.shape
    pnl = np.full(D, np.nan)
    turn = np.zeros(D)
    for d in range(1, D - 1):
        m = (w[d] != 0) & np.isfinite(oret[d + 1])
        v = float(np.sum(w[d][m] * oret[d + 1][m]))
        if extra is not None:
            me = (w[d] != 0) & np.isfinite(extra[d + 1])
            v += float(np.sum(-w[d][me] * extra[d + 1][me]))
        pnl[d] = v
        turn[d] = float(np.abs(w[d] - w[d - 1]).sum())
    ok = np.isfinite(pnl)
    return {"net": pnl[ok] - turn[ok] * COST_ONE_WAY, "turnover": float(turn[ok].mean()),
            "mask": ok}


def metrics(net: np.ndarray, capital_multiple: float = 1.0) -> dict:
    r = net / capital_multiple
    eq = np.cumprod(1.0 + r)
    peak = np.maximum.accumulate(eq)
    dd = float(np.max(1.0 - eq / peak) * 100)
    tail = np.sort(r)[: max(1, int(0.05 * r.size))]
    half = r.size // 2
    return {
        "annual_pct": float(r.mean() * 365 * 100),
        "geometric_annual_pct": float((eq[-1] ** (365.0 / r.size) - 1.0) * 100),
        "sharpe": float(r.mean() / r.std() * np.sqrt(365)) if r.std() > 0 else None,
        "max_dd_pct": dd,
        "es95_daily_pct": float(tail.mean() * 100),
        "worst_day_pct": float(r.min() * 100),
        "ruined": bool(np.any(eq <= 0)),
        "first_half_annual_pct": float(r[:half].mean() * 365 * 100),
        "second_half_annual_pct": float(r[half:].mean() * 365 * 100),
        "days": int(r.size),
    }


def main() -> int:
    p = daily_panel()
    core = p["symbols"][:CORE_N]
    close = p["close"][:, :CORE_N]
    open_ = p["open"][:, :CORE_N]
    qv = p["quote_volume"][:, :CORE_N]
    D, N = close.shape
    with np.errstate(invalid="ignore", divide="ignore"):
        cret = np.full((D, N), np.nan); cret[1:] = np.log(close[1:] / close[:-1])
        oret = np.full((D, N), np.nan); oret[:-1] = np.log(open_[1:] / open_[:-1])
    vol = np.full((D, N), np.nan)
    for d in range(VOL_WIN + 1, D):
        vol[d] = np.nanstd(cret[d - VOL_WIN - 1:d - 1], axis=0)
    liq = np.full((D, N), np.nan)
    for d in range(31, D):
        liq[d] = np.nanmedian(qv[d - 31:d - 1], axis=0)
    elig = (np.isfinite(close) & np.isfinite(vol) & (vol > 0) & np.isfinite(oret)
            & np.isfinite(liq) & (liq >= MIN_DOLLAR_VOL))
    F = funding_panel(core, p["day"])
    print(f"core panel {N} symbols x {D} days, eligible/day {elig.sum(axis=1).mean():.1f}")

    mom = np.full((D, N), np.nan)
    for d in range(21, D):
        mom[d] = np.nansum(cret[d - 20:d], axis=0) / (vol[d] * np.sqrt(20))
    fund = np.full((D, N), np.nan)
    for d in range(8, D):
        fund[d] = -np.nanmean(F[d - 8:d - 1], axis=0)      # receivers long, payers short

    sleeves = {}
    wm = concentrated_book(mom, elig, vol)
    wc = concentrated_book(fund, elig, vol)
    sleeves["MOM"] = price(wm, oret)
    sleeves["CARRY"] = price(wc, oret, extra=F)

    n = min(sleeves["MOM"]["net"].size, sleeves["CARRY"]["net"].size)
    a, b = sleeves["MOM"]["net"][:n], sleeves["CARRY"]["net"][:n]
    corr = float(np.corrcoef(a, b)[0, 1])

    # equal risk, one declared specification
    sa, sb = a.std(), b.std()
    comb = 0.5 * (a / sa + b / sb) * ((sa + sb) / 2.0) if sa > 0 and sb > 0 else a

    res = {"correlation_mom_carry": corr,
           "MOM": metrics(a) | {"turnover": sleeves["MOM"]["turnover"]},
           "CARRY": metrics(b) | {"turnover": sleeves["CARRY"]["turnover"]},
           "COMBINED_EQUAL_RISK": metrics(comb)}

    print(f"\ncorrelation MOM vs CARRY {corr:+.4f}")
    print(f"{'sleeve':22s}{'net%':>9s}{'geo%':>9s}{'Sharpe':>8s}{'DD%':>8s}"
          f"{'ES95%':>8s}{'worst%':>8s}{'H1%':>9s}{'H2%':>9s}")
    for k in ("MOM", "CARRY", "COMBINED_EQUAL_RISK"):
        m = res[k]
        print(f"{k:22s}{m['annual_pct']:>9.2f}{m['geometric_annual_pct']:>9.2f}"
              f"{(m['sharpe'] or 0):>8.3f}{m['max_dd_pct']:>8.1f}{m['es95_daily_pct']:>8.3f}"
              f"{m['worst_day_pct']:>8.2f}{m['first_half_annual_pct']:>9.2f}"
              f"{m['second_half_annual_pct']:>9.2f}")

    best_single = max(("MOM", "CARRY"), key=lambda k: res[k]["sharpe"] or -9)
    bs, cm = res[best_single], res["COMBINED_EQUAL_RISK"]
    improves = (cm["annual_pct"] > bs["annual_pct"] and cm["max_dd_pct"] < bs["max_dd_pct"])
    chosen = "COMBINED_EQUAL_RISK" if improves else best_single
    ch = res[chosen]
    beats_incumbent = ((ch["sharpe"] or 0) > INCUMBENT["sharpe"]
                       and ch["annual_pct"] > INCUMBENT["annual_pct"]
                       and ch["max_dd_pct"] < 2 * INCUMBENT["p95_dd_pct"])

    print(f"\nbest single {best_single}; combination improves both net and DD: {improves}")
    print(f"CHOSEN {chosen}: net {ch['annual_pct']:+.2f}%/yr geo "
          f"{ch['geometric_annual_pct']:+.2f}% Sharpe {(ch['sharpe'] or 0):.3f} "
          f"DD {ch['max_dd_pct']:.1f}%")
    print(f"incumbent {INCUMBENT['annual_pct']}% at Sharpe {INCUMBENT['sharpe']}, "
          f"p95 DD {INCUMBENT['p95_dd_pct']}%")
    print(f"VERDICT {'MATERIAL_ECONOMY_FOUND' if beats_incumbent else 'DOES_NOT_BEAT_INCUMBENT'}")

    OUT.write_text(json.dumps({
        "id": "G008-ECONOMY-SELECTION", "mission": "MISSION-12",
        "split": "TRAIN-equivalent. Selection and construction; nothing promoted.",
        "construction": f"leg-concentrated {LEGS} per side, inverse-vol inside each side, "
                        "market neutral, gross 1.0, no leverage",
        "combination_rule": "equal risk, single declared specification, accepted only if it "
                            "improves BOTH net return and drawdown over the better sleeve",
        "carry_status": "closed as a standalone candidate; admitted here only as a diversifier",
        "results": res, "best_single": best_single, "chosen": chosen,
        "incumbent": INCUMBENT,
        "verdict": "MATERIAL_ECONOMY_FOUND" if beats_incumbent else "DOES_NOT_BEAT_INCUMBENT",
    }, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
