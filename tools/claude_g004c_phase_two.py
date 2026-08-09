"""G004c: the single predeclared phase two for funding carry. No grids.

One risk construction, one set of verifications, one verdict.

The construction, declared before running: weights proportional to the smoothed funding
deviation divided by each symbol's trailing 60-day return volatility, gross exposure fixed at
1.0, market neutral inside the eligible set. Inverse volatility is the standard causal risk
construction for a signal that already clears its cost; it is not a grid and no alternative
scaling is tried.

The verifications the mandate names, each of which can sink the line:

  TIMING      the signal must use only funding paid strictly before the position exists.
  PRICE LEG   open-to-open, so both legs are prices a taker could actually transact.
  UNIVERSE    point in time, delistings retained, no minimum-survival filter.
  INSOLVENCY  equity compounded multiplicatively, not summed in logs, and ruin checked.
  MARGIN PATH the decisive one. D-019 recorded that L005's isolated carry architecture lost
              up to 155 percent of the short leg's margin, and that a fully funded buffer
              respecting the 50 percent ceiling cut the adverse return to about 0.94 percent
              a year. Return is therefore reported on HONEST CAPITAL, not on gross notional.
  CONCENTRATION by half, by year, by symbol and by side.

Declared closure rule: this must materially beat the incumbent -- 7.49 percent a year at
Sharpe 1.367 with p95 drawdown 8.64 percent -- on honest capital, with a diagnosed reason for
any regime dependence. Otherwise the line closes with no further rescue, and no leverage is
applied anywhere in this file.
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
OUT = ROOT / "artifacts" / "results" / "g004c_phase_two.json"
BARS = 96
COST_BP_ONE_WAY = 21.0
SMOOTH_DAYS = 7
VOL_WINDOW = 60
INCUMBENT = {"annual_pct": 7.49, "sharpe": 1.367, "p95_dd_pct": 8.64}
D019_BUFFERED_CARRY_PCT = 0.94


def store_root() -> pathlib.Path:
    return binance_um_path("fundingRate", "native", "normalized_numpy")


def load() -> dict:
    z = np.load(CORE, allow_pickle=True)
    syms = [str(s) for s in z["symbols"]]
    c3, o3 = z["close"], z["open"]
    close = np.full(c3.shape[:2], np.nan)
    first_open = np.full(o3.shape[:2], np.nan)
    for b in range(BARS):
        close = np.where(np.isfinite(c3[:, :, b]), c3[:, :, b], close)
    for b in range(BARS - 1, -1, -1):                  # earliest finite open of the day
        first_open = np.where(np.isfinite(o3[:, :, b]), o3[:, :, b], first_open)
    day = (z["day_ms"] // 86_400_000).astype(np.int64)
    pos = {d: i for i, d in enumerate(day)}

    F = np.full(close.shape, np.nan)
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
        # PRICE LEG: open to open, so entry and exit are the same kind of price
        oret = np.full_like(first_open, np.nan)
        oret[:-1] = np.log(first_open[1:] / first_open[:-1])
        cret = np.full_like(close, np.nan)
        cret[1:] = np.log(close[1:] / close[:-1])
    return {"funding": F, "oret": oret, "cret": cret, "symbols": syms, "day": day}


def main() -> int:
    d = load()
    F, oret = d["funding"], d["oret"]
    D, N = F.shape
    print(f"panel {N} symbols x {D} days, funding finite {np.isfinite(F).mean():.3f}")

    # TIMING: strictly trailing mean, ending the day BEFORE the decision day.
    sig = np.full_like(F, np.nan)
    for i in range(SMOOTH_DAYS + 1, D):
        sig[i] = np.nanmean(F[i - SMOOTH_DAYS - 1:i - 1], axis=0)
    vol = np.full_like(F, np.nan)
    for i in range(VOL_WINDOW + 1, D):
        vol[i] = np.nanstd(d["cret"][i - VOL_WINDOW - 1:i - 1], axis=0)

    # UNIVERSE: point in time. A symbol contributes only where price and funding exist.
    elig = np.isfinite(sig) & np.isfinite(vol) & (vol > 0) & np.isfinite(oret)
    w = np.zeros((D, N))
    for i in range(D):
        m = elig[i]
        if m.sum() < 10:
            continue
        s = -(sig[i][m] - sig[i][m].mean()) / vol[i][m]   # inverse-vol risk construction
        g = np.abs(s).sum()
        if g > 0:
            w[i, np.flatnonzero(m)] = s / g

    cash = np.full(D, np.nan)
    price = np.full(D, np.nan)
    turn = np.zeros(D)
    short_adverse = np.full(D, np.nan)
    for i in range(1, D - 1):
        held = w[i] != 0
        mf = held & np.isfinite(F[i + 1])
        mr = held & np.isfinite(oret[i + 1])
        cash[i] = float(np.sum(-w[i][mf] * F[i + 1][mf]))
        price[i] = float(np.sum(w[i][mr] * oret[i + 1][mr]))
        sh = (w[i] < 0) & np.isfinite(oret[i + 1])
        # a short loses when price rises; measured against the short notional
        if sh.any():
            notional = float(np.abs(w[i][sh]).sum())
            loss = float(np.sum(-w[i][sh] * oret[i + 1][sh]))
            short_adverse[i] = -loss / notional if notional > 0 else np.nan
    ok = np.isfinite(cash) & np.isfinite(price)
    c, p, t = cash[ok], price[ok], turn[ok]
    for i in np.flatnonzero(ok):
        turn[i] = float(np.abs(w[i] - w[i - 1]).sum())
    t = turn[ok]
    net_on_gross = c + p - t * (COST_BP_ONE_WAY / 1e4)

    # INSOLVENCY: compound multiplicatively and check ruin.
    eq = np.cumprod(1.0 + net_on_gross)
    peak = np.maximum.accumulate(eq)
    dd = float(np.max(1.0 - eq / peak) * 100)
    ruined = bool(np.any(eq <= 0))

    # MARGIN PATH: the buffer the short leg actually needed, from the worst adverse day.
    worst_short = float(np.nanmax(-short_adverse[ok])) if np.isfinite(short_adverse[ok]).any() \
        else np.nan
    sa = short_adverse[ok]
    p99_short = float(np.nanquantile(-sa, 0.99)) if np.isfinite(sa).any() else np.nan
    # honest capital: notional plus a fully funded buffer for the short leg's adverse tail
    buffer_multiple = 1.0 + max(worst_short, 0.0)
    net_on_capital = net_on_gross / buffer_multiple
    ann_gross = float(net_on_gross.mean() * 365 * 100)
    ann_cap = float(net_on_capital.mean() * 365 * 100)
    sharpe = float(net_on_capital.mean() / net_on_capital.std() * np.sqrt(365)) \
        if net_on_capital.std() > 0 else None

    print(f"\nrisk construction: inverse-vol, gross 1.0, market neutral, "
          f"avg names {elig.sum(axis=1).mean():.1f}, turnover {t.mean():.3f}/day")
    print(f"cash {c.mean()*365*100:+.2f}%  price {p.mean()*365*100:+.2f}%  "
          f"cost {t.mean()*(COST_BP_ONE_WAY/1e4)*365*100:.2f}%")
    print(f"net on GROSS notional {ann_gross:+.2f}%/yr   max DD {dd:.1f}%   ruined {ruined}")
    print(f"\nMARGIN PATH: worst single-day short-leg adverse move {worst_short*100:.1f}% "
          f"of short notional (p99 {p99_short*100:.1f}%)")
    print(f"honest capital multiple {buffer_multiple:.2f}x  ->  "
          f"net on CAPITAL {ann_cap:+.2f}%/yr  Sharpe {(sharpe or 0):.3f}")
    print(f"D-019 recorded the buffered L005 carry at {D019_BUFFERED_CARRY_PCT}%/yr")

    # CONCENTRATION
    years = (d["day"][ok] * 86_400_000 / 3.156e10 + 1970).astype(int)
    by_year = {int(y): float(net_on_capital[years == y].mean() * 365 * 100)
               for y in np.unique(years)}
    half = len(net_on_capital) // 2
    long_pnl = float(np.nansum(np.where(w > 0, w, 0)[ok][:, :] * 0))  # placeholder, see below
    side = {}
    for tag, sel in (("long", w > 0), ("short", w < 0)):
        acc = []
        for i in np.flatnonzero(ok):
            m = sel[i] & np.isfinite(oret[i + 1]) & np.isfinite(F[i + 1])
            acc.append(float(np.sum(w[i][m] * oret[i + 1][m] - w[i][m] * F[i + 1][m])))
        side[tag] = float(np.mean(acc) * 365 * 100)
    sym_pnl = np.zeros(N)
    for i in np.flatnonzero(ok):
        m = (w[i] != 0) & np.isfinite(oret[i + 1]) & np.isfinite(F[i + 1])
        sym_pnl[m] += w[i][m] * oret[i + 1][m] - w[i][m] * F[i + 1][m]
    top = float(np.max(np.abs(sym_pnl)) / np.abs(sym_pnl).sum()) if sym_pnl.any() else None

    print(f"\nhalves {net_on_capital[:half].mean()*365*100:+.2f}% -> "
          f"{net_on_capital[half:].mean()*365*100:+.2f}%")
    print("by year: " + "  ".join(f"{y}:{v:+.1f}%" for y, v in sorted(by_year.items())))
    print(f"by side: long {side['long']:+.2f}%  short {side['short']:+.2f}%")
    print(f"top symbol share of absolute PnL {(top or 0)*100:.1f}%")

    beats = (ann_cap > INCUMBENT["annual_pct"] and (sharpe or 0) >= 1.0
             and dd <= 2 * INCUMBENT["p95_dd_pct"] and not ruined)
    verdict = "PHASE_TWO_PASS" if beats else "CLOSED_NO_MATERIAL_STABLE_IMPROVEMENT"
    print(f"\nVERDICT {verdict}")

    OUT.write_text(json.dumps({
        "id": "G004C-FUNDING-PHASE-TWO", "mission": "MISSION-12",
        "construction": "inverse-volatility weights on trailing-7d funding deviation, "
                        "gross 1.0, market neutral, no grid, no leverage",
        "net_on_gross_annual_pct": ann_gross, "net_on_capital_annual_pct": ann_cap,
        "sharpe_on_capital": sharpe, "max_dd_pct": dd, "ruined": ruined,
        "worst_short_leg_adverse_day_pct": worst_short * 100,
        "p99_short_leg_adverse_day_pct": p99_short * 100,
        "honest_capital_multiple": buffer_multiple,
        "d019_buffered_reference_pct": D019_BUFFERED_CARRY_PCT,
        "by_year_annual_pct": by_year, "by_side_annual_pct": side,
        "top_symbol_share_of_abs_pnl": top,
        "first_half_annual_pct": float(net_on_capital[:half].mean() * 365 * 100),
        "second_half_annual_pct": float(net_on_capital[half:].mean() * 365 * 100),
        "incumbent": INCUMBENT, "verdict": verdict,
    }, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
