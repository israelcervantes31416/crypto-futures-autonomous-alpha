"""G003: the single bounded test of the daily family at full breadth on 206 symbols.

Predeclared inline, deliberately minimal -- this is screening, and the mandate is to spend
tokens on finding magnitude rather than on ceremony. Full rigour is reserved for survivors.

Frozen before running: three momentum lookbacks and one short-term reversal, each risk
normalised by trailing daily volatility, cross-sectionally demeaned inside the eligible set
so the book is market neutral by construction, weights proportional to the z-score with
gross exposure fixed at 1.0, and NO top-N truncation -- the whole point is breadth, since
the incumbent daily family used 40 frozen symbols and 8 legs per side.

Decision at the close of day d, held from d to d+1. Cost is charged on turnover at the
conservative 42bp round trip, with the measured 26bp reported beside it and never in place
of it (D-056).

Declared reading rule, before the first number: this passes only on a MATERIAL economic
jump over the incumbent 7.49% annual at Sharpe 1.367. Anything else is an auxiliary sleeve
or a closure, and no optimisation chain is opened around it.
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from greenfield.flow_state import load_panels  # noqa: E402

OUT = ROOT / "artifacts" / "results" / "g003_daily_breadth.json"
PANELS = [ROOT / "data" / "derived" / "intraday" / "train_15m_panel.npz",
          ROOT / "data" / "derived" / "intraday" / "train_15m_thin_stratum.npz"]

BARS = 96
MIN_DOLLAR_VOL = 5e6          # trailing 30-day median, causal
VOL_WINDOW = 60
LOOKBACKS = {"MOM_5": 5, "MOM_20": 20, "MOM_60": 60}
ROUND_TRIP_BP = {"conservative_42": 42.0, "measured_26": 26.0}
INCUMBENT = {"annual_pct": 7.49, "sharpe": 1.367}


def to_daily(panel: dict) -> dict:
    """Last finite close and summed dollar volume per day, per symbol."""
    T, N = panel["close"].shape
    D = T // BARS
    close = panel["close"][: D * BARS].reshape(D, BARS, N)
    qv = panel["quote_volume"][: D * BARS].reshape(D, BARS, N)
    last = np.full((D, N), np.nan)
    for b in range(BARS):                       # later bars overwrite earlier ones
        v = close[:, b, :]
        last = np.where(np.isfinite(v), v, last)
    return {"close": last, "dollar_vol": np.nansum(qv, axis=1), "symbols": panel["symbols"]}


def trailing_median(x: np.ndarray, window: int) -> np.ndarray:
    out = np.full_like(x, np.nan)
    for d in range(window, x.shape[0]):
        out[d] = np.nanmedian(x[d - window:d], axis=0)
    return out


def run(daily: dict) -> dict:
    close = daily["close"]
    D, N = close.shape
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = np.full((D, N), np.nan)
        ret[1:] = np.log(close[1:] / close[:-1])

    liq = trailing_median(daily["dollar_vol"], 30)
    vol = np.full((D, N), np.nan)
    for d in range(VOL_WINDOW, D):
        vol[d] = np.nanstd(ret[d - VOL_WINDOW:d], axis=0)

    eligible = np.isfinite(close) & np.isfinite(vol) & (vol > 0) & \
        np.isfinite(liq) & (liq >= MIN_DOLLAR_VOL)

    results = {}
    for name, lb in LOOKBACKS.items():
        raw = np.full((D, N), np.nan)
        for d in range(lb + 1, D):
            raw[d] = np.nansum(ret[d - lb + 1:d + 1], axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            sig = raw / (vol * np.sqrt(lb))

        w = np.zeros((D, N))
        for d in range(D):
            m = eligible[d] & np.isfinite(sig[d])
            if m.sum() < 10:
                continue
            s = sig[d][m]
            s = s - s.mean()                      # market neutral inside the eligible set
            sd = s.std()
            if sd <= 0:
                continue
            z = s / sd
            g = np.abs(z).sum()
            if g <= 0:
                continue
            w[d, np.flatnonzero(m)] = z / g        # gross exposure 1.0

        # held from d to d+1; turnover charged on the change into day d
        gross_pnl = np.full(D, np.nan)
        turnover = np.zeros(D)
        for d in range(1, D - 1):
            r = ret[d + 1]
            ok = np.isfinite(r) & (w[d] != 0)
            gross_pnl[d] = float(np.sum(w[d][ok] * r[ok]))
            turnover[d] = float(np.abs(w[d] - w[d - 1]).sum())

        row = {"lookback": lb, "avg_eligible": float(eligible.sum(axis=1).mean()),
               "avg_turnover": float(np.nanmean(turnover[turnover > 0]))}
        g = gross_pnl[np.isfinite(gross_pnl)]
        t = turnover[np.isfinite(gross_pnl)]
        row["gross_annual_pct"] = float(g.mean() * 365 * 100)
        # information coefficient: cross-sectional correlation of signal with next return
        ics = []
        for d in range(VOL_WINDOW, D - 1):
            m = eligible[d] & np.isfinite(sig[d]) & np.isfinite(ret[d + 1])
            if m.sum() >= 20:
                a, b = sig[d][m], ret[d + 1][m]
                if a.std() > 0 and b.std() > 0:
                    ics.append(float(np.corrcoef(a, b)[0, 1]))
        row["ic_mean"] = float(np.mean(ics)) if ics else None
        row["ic_days"] = len(ics)

        for tag, bp in ROUND_TRIP_BP.items():
            net = g - t * (bp / 2.0 / 1e4)         # one-way cost on each unit of turnover
            ann = net.mean() * 365
            sd = net.std()
            eq = np.cumsum(net)
            dd = float(np.max(np.maximum.accumulate(eq) - eq))
            half = len(net) // 2
            row[tag] = {
                "annual_pct": float(ann * 100),
                "sharpe": float(net.mean() / sd * np.sqrt(365)) if sd > 0 else None,
                "max_dd_pct": dd * 100,
                "first_half_annual_pct": float(net[:half].mean() * 365 * 100),
                "second_half_annual_pct": float(net[half:].mean() * 365 * 100),
            }
        results[name] = row
    return results


def main() -> int:
    panel = load_panels(PANELS)
    daily = to_daily(panel)
    print(f"daily panel {daily['close'].shape[1]} symbols x {daily['close'].shape[0]} days")
    res = run(daily)

    print(f"\n{'signal':10s}{'eligible':>10s}{'turnover':>10s}{'IC':>9s}{'gross%':>9s}"
          f"{'net% @42bp':>12s}{'Sharpe':>8s}{'DD%':>7s}{'H1%':>8s}{'H2%':>8s}")
    for name, r in res.items():
        c = r["conservative_42"]
        print(f"{name:10s}{r['avg_eligible']:>10.1f}{r['avg_turnover']:>10.3f}"
              f"{(r['ic_mean'] or 0):>9.4f}{r['gross_annual_pct']:>9.2f}"
              f"{c['annual_pct']:>12.2f}{(c['sharpe'] or 0):>8.3f}{c['max_dd_pct']:>7.1f}"
              f"{c['first_half_annual_pct']:>8.2f}{c['second_half_annual_pct']:>8.2f}")

    print(f"\nincumbent daily family: {INCUMBENT['annual_pct']}% annual at Sharpe "
          f"{INCUMBENT['sharpe']}")
    best = max(res.items(), key=lambda kv: kv[1]["conservative_42"]["sharpe"] or -9)
    bs = best[1]["conservative_42"]
    material = (bs["sharpe"] or 0) > INCUMBENT["sharpe"] * 1.5 and \
        bs["annual_pct"] > INCUMBENT["annual_pct"] * 2
    print(f"best: {best[0]} net {bs['annual_pct']:.2f}% Sharpe {bs['sharpe']:.3f}")
    print(f"VERDICT {'MATERIAL_JUMP' if material else 'NO_MATERIAL_JUMP_SLEEVE_OR_CLOSE'}")

    OUT.write_text(json.dumps({
        "id": "G003-DAILY-BREADTH-206",
        "mission": "MISSION-12",
        "split": "TRAIN, consumed. Screening only.",
        "declared_reading_rule": "passes only on a material jump over the incumbent "
                                 "7.49% annual at Sharpe 1.367; otherwise auxiliary sleeve "
                                 "or closure, and no optimisation chain is opened",
        "cost_rule": "D-056: 42bp conservative is the decision number; 26bp reported beside",
        "incumbent": INCUMBENT,
        "results": res,
        "verdict": "MATERIAL_JUMP" if material else "NO_MATERIAL_JUMP_SLEEVE_OR_CLOSE",
    }, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
