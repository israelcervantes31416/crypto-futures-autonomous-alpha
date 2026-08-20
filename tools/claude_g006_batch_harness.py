"""G006: one compact batch harness for several orthogonal hypotheses. Screening only.

Shared acquisition, shared cost model, shared controls, shared reporting, one verdict table.
No lineage narrative per hypothesis and no deep infrastructure for anything that has not yet
shown magnitude.

Predeclared before the first number, for every hypothesis in the batch:

  horizon    daily. The 15-minute grid is closed: three studies showed available signal there
             is 1 to 13bp against 13 to 42bp of cost.
  timing     signal from data through the close of day d, held from d to d+1, open to open.
  book       market neutral inside the point-in-time eligible set, gross exposure 1.0,
             inverse-volatility weights -- the construction G004c showed to be the right one.
  cost       42bp round trip charged on turnover, one-way 21bp (D-056 conservative).
  controls   PLACEBO, the same signal permuted across symbols within each day, which keeps
             the time and volatility structure and destroys only the symbol pairing; and
             CONCENTRATION, the top symbol's share of absolute PnL.
  auto-close net annual <= 0, OR net not materially above the placebo, OR top symbol above
             25 percent of absolute PnL. Closure is automatic and needs no narrative.

Hypotheses, each using information not previously used as a signal in this project:

  TICKET_SIZE     quote volume divided by trade count -- the average trade size. Large tickets
                  are institutional rather than retail flow. Never used here.
  VOLUME_SHOCK    volume z-score against its own trailing distribution: attention shock.
  LIQUIDATION_PX  a large adverse move while funding points the other way, which is the
                  signature of forced deleveraging rather than of information. Combines
                  funding with price and is not either one alone.
  DISPERSION_REG  cross-sectional return dispersion as a regime state, conditioning a
                  short-horizon reversal bet.
  BREADTH_REG     fraction of the eligible universe up on the day, as a market-wide state.

Deferred to a later batch for want of acquisition, and named so the gap is visible rather
than implied: open interest and long/short ratios need the daily metrics archive, which is one
file per symbol-day; multivenue lead-lag needs a second venue; book resilience needs more than
the 14 days of depth currently on disk.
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
THIN = ROOT / "data" / "derived" / "intraday" / "train_15m_thin_stratum.npz"
OUT = ROOT / "artifacts" / "results" / "g006_batch.json"

BARS = 96
COST_ONE_WAY = 21.0 / 1e4
VOL_WIN = 60
Z_WIN = 60
MIN_DOLLAR_VOL = 5e6
MIN_NAMES = 10
PLACEBO_MARGIN = 2.0          # net must exceed the placebo by this multiple to survive
MAX_TOP_SYMBOL = 0.25
SEED = 20260806


def funding_root() -> pathlib.Path:
    return binance_um_path("fundingRate", "native", "normalized_numpy")


def daily_panel() -> dict:
    """Daily last close, first open, dollar volume, trade count, per symbol."""
    parts, syms, day = [], [], None
    for p in (CORE, THIN):
        z = np.load(p, allow_pickle=True)
        s = [str(x) for x in z["symbols"]]
        keep = [i for i, x in enumerate(s) if x not in syms]
        syms += [s[i] for i in keep]
        if day is None:
            day = (z["day_ms"] // 86_400_000).astype(np.int64)
        d = {}
        for f in ("close", "open", "quote_volume", "trades"):
            a = z[f][:, keep, :]
            if f == "close":
                v = np.full(a.shape[:2], np.nan)
                for b in range(BARS):
                    v = np.where(np.isfinite(a[:, :, b]), a[:, :, b], v)
            elif f == "open":
                v = np.full(a.shape[:2], np.nan)
                for b in range(BARS - 1, -1, -1):
                    v = np.where(np.isfinite(a[:, :, b]), a[:, :, b], v)
            else:
                v = np.nansum(a, axis=2)
            d[f] = v
        parts.append(d)
    out = {f: np.concatenate([p[f] for p in parts], axis=1)
           for f in ("close", "open", "quote_volume", "trades")}
    out["symbols"], out["day"] = syms, day
    return out


def funding_panel(syms: list, day: np.ndarray) -> np.ndarray:
    F = np.full((day.size, len(syms)), np.nan)
    pos = {d: i for i, d in enumerate(day)}
    for j, s in enumerate(syms):
        f = funding_root() / f"{s}.npy"
        if not f.exists():
            continue
        a = np.load(f)
        fd = (a[:, 0] // 86_400_000).astype(np.int64)
        for dd in np.unique(fd):
            if dd in pos:
                F[pos[dd], j] = a[fd == dd, 1].sum()
    return F


def zscore(x: np.ndarray, win: int = Z_WIN) -> np.ndarray:
    """Trailing z-score per symbol, ending strictly before the current day."""
    D = x.shape[0]
    out = np.full_like(x, np.nan)
    for d in range(win + 1, D):
        ref = x[d - win - 1:d - 1]
        mu, sd = np.nanmean(ref, axis=0), np.nanstd(ref, axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[d] = np.where(sd > 0, (x[d] - mu) / sd, np.nan)
    return out


def evaluate(sig: np.ndarray, elig: np.ndarray, vol: np.ndarray, oret: np.ndarray,
             rng: np.random.Generator) -> dict:
    """One hypothesis: build the book, price it, placebo it, measure concentration."""
    D, N = sig.shape

    def book(s: np.ndarray) -> np.ndarray:
        w = np.zeros((D, N))
        for d in range(D):
            m = elig[d] & np.isfinite(s[d])
            if m.sum() < MIN_NAMES:
                continue
            v = (s[d][m] - s[d][m].mean()) / vol[d][m]
            g = np.abs(v).sum()
            if g > 0:
                w[d, np.flatnonzero(m)] = v / g
        return w

    def price(w: np.ndarray) -> tuple:
        pnl = np.full(D, np.nan)
        turn = np.zeros(D)
        sym = np.zeros(N)
        for d in range(1, D - 1):
            m = (w[d] != 0) & np.isfinite(oret[d + 1])
            pnl[d] = float(np.sum(w[d][m] * oret[d + 1][m]))
            turn[d] = float(np.abs(w[d] - w[d - 1]).sum())
            sym[m] += w[d][m] * oret[d + 1][m]
        ok = np.isfinite(pnl)
        net = pnl[ok] - turn[ok] * COST_ONE_WAY
        return net, sym, float(turn[ok].mean())

    net, sym, turn = price(book(sig))
    shuf = np.full_like(sig, np.nan)
    for d in range(D):
        m = np.isfinite(sig[d])
        idx = np.flatnonzero(m)
        if idx.size > 1:
            shuf[d, idx] = sig[d, idx][rng.permutation(idx.size)]
    pnet, _, _ = price(book(shuf))

    half = len(net) // 2
    eq = np.cumprod(1.0 + net)
    peak = np.maximum.accumulate(eq)
    top = float(np.max(np.abs(sym)) / np.abs(sym).sum()) if np.abs(sym).sum() > 0 else 1.0
    ann = float(net.mean() * 365 * 100)
    pann = float(pnet.mean() * 365 * 100)
    survives = (ann > 0 and abs(ann) > PLACEBO_MARGIN * abs(pann) and top <= MAX_TOP_SYMBOL
                and net[:half].mean() > 0 and net[half:].mean() > 0)
    return {
        "net_annual_pct": ann, "placebo_annual_pct": pann,
        "sharpe": float(net.mean() / net.std() * np.sqrt(365)) if net.std() > 0 else None,
        "max_dd_pct": float(np.max(1.0 - eq / peak) * 100),
        "turnover": turn, "top_symbol_share": top,
        "first_half_annual_pct": float(net[:half].mean() * 365 * 100),
        "second_half_annual_pct": float(net[half:].mean() * 365 * 100),
        "days": int(len(net)),
        "verdict": "SURVIVOR" if survives else "AUTO_CLOSED",
    }


def main() -> int:
    p = daily_panel()
    close, open_, qv, tr = p["close"], p["open"], p["quote_volume"], p["trades"]
    D, N = close.shape
    print(f"daily panel {N} symbols x {D} days")

    with np.errstate(invalid="ignore", divide="ignore"):
        cret = np.full((D, N), np.nan)
        cret[1:] = np.log(close[1:] / close[:-1])
        oret = np.full((D, N), np.nan)
        oret[:-1] = np.log(open_[1:] / open_[:-1])
        ticket = np.where(tr > 0, qv / tr, np.nan)

    vol = np.full((D, N), np.nan)
    for d in range(VOL_WIN + 1, D):
        vol[d] = np.nanstd(cret[d - VOL_WIN - 1:d - 1], axis=0)
    liq = np.full((D, N), np.nan)
    for d in range(31, D):
        liq[d] = np.nanmedian(qv[d - 31:d - 1], axis=0)
    elig = (np.isfinite(close) & np.isfinite(vol) & (vol > 0) & np.isfinite(oret)
            & np.isfinite(liq) & (liq >= MIN_DOLLAR_VOL))
    print(f"eligible names/day {elig.sum(axis=1).mean():.1f}")

    F = funding_panel(p["symbols"], p["day"])
    zmove = np.where(np.isfinite(vol) & (vol > 0), cret / vol, np.nan)
    disp = np.nanstd(np.where(elig, cret, np.nan), axis=1)
    breadth = np.nanmean(np.where(elig, cret > 0, np.nan), axis=1)

    hyps = {
        "TICKET_SIZE": zscore(ticket),
        "VOLUME_SHOCK": zscore(qv),
        # forced deleveraging: a big move against the direction funding is pushing
        "LIQUIDATION_PX": np.where(np.isfinite(F) & np.isfinite(zmove),
                                   -zmove * np.sign(F), np.nan),
        # reversal, scaled by how dispersed the cross-section is that day
        "DISPERSION_REG": -zmove * (disp / np.nanmean(disp))[:, None],
        # reversal, scaled by how one-sided the market is that day
        "BREADTH_REG": -zmove * ((breadth - 0.5) * 2.0)[:, None],
    }

    rng = np.random.default_rng(SEED)
    res = {}
    print(f"\n{'hypothesis':16s}{'net%':>8s}{'placebo%':>10s}{'Sharpe':>8s}{'DD%':>7s}"
          f"{'turn':>7s}{'topsym':>8s}{'H1%':>8s}{'H2%':>8s}  verdict")
    for name, sig in hyps.items():
        r = evaluate(sig, elig, vol, oret, rng)
        res[name] = r
        print(f"{name:16s}{r['net_annual_pct']:>8.2f}{r['placebo_annual_pct']:>10.2f}"
              f"{(r['sharpe'] or 0):>8.3f}{r['max_dd_pct']:>7.1f}{r['turnover']:>7.3f}"
              f"{r['top_symbol_share']:>8.3f}{r['first_half_annual_pct']:>8.2f}"
              f"{r['second_half_annual_pct']:>8.2f}  {r['verdict']}")

    survivors = [k for k, v in res.items() if v["verdict"] == "SURVIVOR"]
    print(f"\nsurvivors: {survivors or 'NONE'}")

    OUT.write_text(json.dumps({
        "id": "G006-BATCH-ONE", "mission": "MISSION-12", "phase": "screening batch",
        "split": "TRAIN-equivalent, screening. Cannot promote.",
        "shared": {"horizon": "daily, open to open", "cost_one_way_bp": 21.0,
                   "book": "market neutral, gross 1.0, inverse-volatility weights",
                   "controls": ["PLACEBO permuted across symbols within day",
                                "CONCENTRATION top symbol share of absolute PnL"],
                   "auto_close": "net <= 0, or net not above 2x placebo, or top symbol "
                                 "above 25 percent, or either half negative"},
        "results": res, "survivors": survivors,
        "deferred_for_acquisition": ["open interest and long/short ratios (daily metrics "
                                     "archive, one file per symbol-day)",
                                     "multivenue lead-lag (needs a second venue)",
                                     "book resilience (needs more than 14 days of depth)"],
        "measured_vs_interpretation": "every number here is a measured association on TRAIN. "
                                      "None is a demonstrated cause, and nothing is promoted.",
    }, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
