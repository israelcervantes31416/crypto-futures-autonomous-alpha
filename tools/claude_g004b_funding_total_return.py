"""G004b: the funding carry book's TOTAL return -- cash flow plus price, not cash flow alone.

The first screen computed only the funding collected and reported +41.20% a year gross. That
number is not a return. A book that is long the receivers and short the payers also carries
PRICE risk, and the entire economic question about carry is whether the cash flow is
compensation for an adverse price drift or a premium on top of it. Reporting the cash flow
alone answers nothing, and it flatters the mechanism, so it is completed here.

Two things are measured, both declared before running:

  TOTAL   funding collected PLUS the price return of the same positions, minus turnover cost.
  SMOOTH  the same book built on a trailing 7-day mean of funding instead of one day of it.
          Not an optimisation: funding's cross-sectional autocorrelation is 0.679, so a
          one-day estimate of a persistent quantity is simply the wrong estimator, and the
          first screen's 0.69-per-day turnover is the symptom.

Declared reading rule: the decision number is TOTAL net of the conservative 42bp round trip
charged on turnover. If total net is negative under both specifications, funding carry closes
on magnitude and no further variant is attempted.
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import binance_um_path  # noqa: E402

CORE = ROOT / "data" / "derived" / "intraday" / "train_15m_panel.npz"
OUT = ROOT / "artifacts" / "results" / "g004b_funding_total_return.json"
BARS = 96
COST_BP_ONE_WAY = 21.0
SMOOTH_DAYS = 7


def store_root() -> pathlib.Path:
    return binance_um_path("fundingRate", "native", "normalized_numpy")


def load() -> dict:
    z = np.load(CORE, allow_pickle=True)
    syms = [str(s) for s in z["symbols"]]
    close = z["close"]                                  # (day, symbol, bar)
    last = np.full(close.shape[:2], np.nan)
    for b in range(BARS):
        v = close[:, b] if close.ndim == 2 else close[:, :, b]
        last = np.where(np.isfinite(v), v, last)
    day = (z["day_ms"] // 86_400_000).astype(np.int64)

    F = np.full(last.shape, np.nan)
    pos = {d: i for i, d in enumerate(day)}
    for j, s in enumerate(syms):
        f = store_root() / f"{s}.npy"
        if not f.exists():
            continue
        a = np.load(f)
        fd = (a[:, 0] // 86_400_000).astype(np.int64)
        for dd in np.unique(fd):
            if dd in pos:
                F[pos[dd], j] = a[fd == dd, 1].sum()
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = np.full_like(last, np.nan)
        ret[1:] = np.log(last[1:] / last[:-1])
    return {"funding": F, "ret": ret, "symbols": syms}


def book(signal: np.ndarray) -> np.ndarray:
    """Market-neutral weights against the funding sign, gross exposure 1.0."""
    D, N = signal.shape
    w = np.zeros((D, N))
    for d in range(D):
        m = np.isfinite(signal[d])
        if m.sum() < 10:
            continue
        s = -(signal[d][m] - signal[d][m].mean())      # short the payers
        g = np.abs(s).sum()
        if g > 0:
            w[d, np.flatnonzero(m)] = s / g
    return w


def evaluate(w: np.ndarray, F: np.ndarray, ret: np.ndarray) -> dict:
    D = w.shape[0]
    cash = np.full(D, np.nan)
    price = np.full(D, np.nan)
    turn = np.zeros(D)
    for d in range(1, D - 1):
        held = w[d] != 0
        mf = held & np.isfinite(F[d + 1])
        mr = held & np.isfinite(ret[d + 1])
        cash[d] = float(np.sum(-w[d][mf] * F[d + 1][mf]))
        price[d] = float(np.sum(w[d][mr] * ret[d + 1][mr]))
        turn[d] = float(np.abs(w[d] - w[d - 1]).sum())
    ok = np.isfinite(cash) & np.isfinite(price)
    c, p, t = cash[ok], price[ok], turn[ok]
    total = c + p - t * (COST_BP_ONE_WAY / 1e4)
    half = len(total) // 2
    eq = np.cumsum(total)
    return {
        "days": int(ok.sum()),
        "cash_annual_pct": float(c.mean() * 365 * 100),
        "price_annual_pct": float(p.mean() * 365 * 100),
        "cost_annual_pct": float(t.mean() * (COST_BP_ONE_WAY / 1e4) * 365 * 100),
        "total_net_annual_pct": float(total.mean() * 365 * 100),
        "sharpe_total_net": float(total.mean() / total.std() * np.sqrt(365))
        if total.std() > 0 else None,
        "max_dd_pct": float(np.max(np.maximum.accumulate(eq) - eq) * 100),
        "avg_turnover": float(t.mean()),
        "first_half_annual_pct": float(total[:half].mean() * 365 * 100),
        "second_half_annual_pct": float(total[half:].mean() * 365 * 100),
    }


def main() -> int:
    d = load()
    F, ret = d["funding"], d["ret"]
    print(f"panel {F.shape[1]} symbols x {F.shape[0]} days, "
          f"funding finite {np.isfinite(F).mean():.3f}")

    smooth = np.full_like(F, np.nan)
    for i in range(SMOOTH_DAYS, F.shape[0]):
        smooth[i] = np.nanmean(F[i - SMOOTH_DAYS:i], axis=0)   # strictly trailing

    specs = {"RAW_1D": F, "SMOOTH_7D": smooth}
    res = {}
    print(f"\n{'spec':12s}{'cash%':>9s}{'price%':>9s}{'cost%':>9s}{'TOTAL%':>9s}"
          f"{'Sharpe':>8s}{'DD%':>8s}{'turn':>7s}{'H1%':>9s}{'H2%':>9s}")
    for name, sig in specs.items():
        r = evaluate(book(sig), F, ret)
        res[name] = r
        print(f"{name:12s}{r['cash_annual_pct']:>9.2f}{r['price_annual_pct']:>9.2f}"
              f"{r['cost_annual_pct']:>9.2f}{r['total_net_annual_pct']:>9.2f}"
              f"{(r['sharpe_total_net'] or 0):>8.3f}{r['max_dd_pct']:>8.1f}"
              f"{r['avg_turnover']:>7.3f}{r['first_half_annual_pct']:>9.2f}"
              f"{r['second_half_annual_pct']:>9.2f}")

    best = max(res.items(), key=lambda kv: kv[1]["total_net_annual_pct"])
    positive = best[1]["total_net_annual_pct"] > 0
    print(f"\nbest {best[0]}: total net {best[1]['total_net_annual_pct']:+.2f}%/yr")
    print(f"VERDICT {'CARRY_SURVIVES_PHASE_ONE' if positive else 'CARRY_CLOSED_ON_MAGNITUDE'}")

    OUT.write_text(json.dumps({
        "id": "G004B-FUNDING-TOTAL-RETURN",
        "mission": "MISSION-12",
        "phase": "tournament phase one",
        "why": "the first screen reported only the funding cash flow, which is not a return. "
               "The price leg of the same positions is the whole economic question about "
               "carry and it is included here.",
        "cost_rule": "D-056: one-way 21bp on turnover, half the conservative 42bp round trip",
        "smoothing_rationale": "funding's cross-sectional autocorrelation is 0.679, so a "
                               "one-day estimate of a persistent quantity is the wrong "
                               "estimator; this is a specification choice, not an "
                               "optimisation over cost",
        "results": res,
        "verdict": "CARRY_SURVIVES_PHASE_ONE" if positive else "CARRY_CLOSED_ON_MAGNITUDE",
    }, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
