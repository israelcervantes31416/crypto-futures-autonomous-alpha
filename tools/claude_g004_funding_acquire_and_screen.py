"""G004: acquire funding-rate history and screen cross-sectional funding carry.

New information, not a new transform of prices. Funding is a cash flow actually paid every
eight hours, so the carry leg needs no price forecast at all, and it is persistent -- which
attacks the turnover problem G003 just exposed, where a daily-rebalanced breadth book turned
over 0.65 of gross per day and paid about 50 percent a year in cost.

Acquisition is public, read-only and unauthenticated: the fapi fundingRate endpoint, no
credentials, no account, no orders, no mainnet trading surface. Authorised as DEVELOPMENT
research by the contract.

Screened inline and minimally, because this is phase one of a tournament. Three hypotheses,
frozen before the first number:

  CARRY      long the most negative funding, short the most positive; the return is the
             funding differential collected, plus whatever price does.
  CROWDING   extreme positive funding marks crowded longs, so take the other side.
  PERSISTENCE does funding predict its own future, which decides whether carry is harvestable
             at low turnover or is a mirage that reprices daily.
"""

from __future__ import annotations

import json
import pathlib
import sys
import time
import urllib.request

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import binance_um_path  # noqa: E402

OUT = ROOT / "artifacts" / "results" / "g004_funding_screen.json"
ENDPOINT = "https://fapi.binance.com/fapi/v1/fundingRate"
CORE = ROOT / "data" / "derived" / "intraday" / "train_15m_panel.npz"

PER_CALL = 500        # the endpoint's real maximum. Asking for 1000 returns 500, and a
                      # pagination loop that stops on a short batch then quits after one
                      # call -- which is exactly what happened on the first run and left a
                      # patchwork of about 9 symbols per day.
SLEEP_S = 0.15
FIRST_TIME_MS = 1_567_000_000_000     # walk forward from 2019-08, before USD-M funding began


def store_root() -> pathlib.Path:
    return binance_um_path("fundingRate", "native", "normalized_numpy")
COST_BP_ONE_WAY = 21.0        # half of the conservative 42bp round trip


def fetch_symbol(symbol: str) -> np.ndarray:
    """All funding records for one symbol, oldest first, as (time_ms, rate)."""
    rows, start, calls = [], FIRST_TIME_MS, 0
    while calls < 40:                      # 40 * 500 records covers well over five years
        calls += 1
        url = f"{ENDPOINT}?symbol={symbol}&limit={PER_CALL}&startTime={start}"
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                batch = json.loads(r.read().decode())
        except Exception as exc:                       # noqa: BLE001
            print(f"    {symbol}: {type(exc).__name__}")
            break
        if not batch:
            break
        rows += [(int(b["fundingTime"]), float(b["fundingRate"])) for b in batch]
        if len(batch) < PER_CALL:
            break
        start = rows[-1][0] + 1
        time.sleep(SLEEP_S)
    return np.array(sorted(set(rows)), dtype=np.float64) if rows else np.empty((0, 2))


def acquire(symbols: list) -> dict:
    store = store_root()
    store.mkdir(parents=True, exist_ok=True)
    out = {}
    for i, s in enumerate(symbols, 1):
        f = store / f"{s}.npy"
        if f.exists():
            out[s] = np.load(f)
            continue
        a = fetch_symbol(s)
        if a.size:
            np.save(f, a)
            out[s] = a
        print(f"  [{i}/{len(symbols)}] {s:12s} {len(a):>6,} records")
    return out


def to_daily_panel(funding: dict) -> dict:
    """Daily summed funding per symbol on a common date axis."""
    day = {s: (a[:, 0] // 86_400_000).astype(np.int64) for s, a in funding.items()}
    all_days = np.unique(np.concatenate(list(day.values())))
    syms = sorted(funding)
    F = np.full((all_days.size, len(syms)), np.nan)
    pos = {d: i for i, d in enumerate(all_days)}
    for j, s in enumerate(syms):
        a, d = funding[s], day[s]
        for dd in np.unique(d):
            F[pos[dd], j] = a[d == dd, 1].sum()
        # 3 payments a day; a day with fewer is partial but still real cash
    return {"funding": F, "symbols": syms, "days": all_days}


def screen(panel: dict, price_ret: np.ndarray | None) -> dict:
    F = panel["funding"]
    D, N = F.shape
    res = {}

    # PERSISTENCE: does today's funding predict tomorrow's, cross-sectionally?
    ics = []
    for d in range(D - 1):
        m = np.isfinite(F[d]) & np.isfinite(F[d + 1])
        if m.sum() >= 10 and F[d][m].std() > 0 and F[d + 1][m].std() > 0:
            ics.append(float(np.corrcoef(F[d][m], F[d + 1][m])[0, 1]))
    res["PERSISTENCE"] = {"autocorr_cross_sectional_mean": float(np.mean(ics)) if ics else None,
                          "days": len(ics)}

    # CARRY: weights against the funding sign, gross 1.0, market neutral, held one day.
    w = np.zeros((D, N))
    for d in range(D):
        m = np.isfinite(F[d])
        if m.sum() < 10:
            continue
        s = F[d][m]
        s = -(s - s.mean())                # short the payers, long the receivers
        g = np.abs(s).sum()
        if g > 0:
            w[d, np.flatnonzero(m)] = s / g

    carry = np.full(D, np.nan)
    turn = np.zeros(D)
    for d in range(1, D - 1):
        m = np.isfinite(F[d + 1]) & (w[d] != 0)
        # the cash flow collected is -w * funding, because a short receives what longs pay
        carry[d] = float(np.sum(-w[d][m] * F[d + 1][m]))
        turn[d] = float(np.abs(w[d] - w[d - 1]).sum())
    ok = np.isfinite(carry)
    c, t = carry[ok], turn[ok]
    net = c - t * (COST_BP_ONE_WAY / 1e4)
    res["CARRY"] = {
        "gross_annual_pct": float(c.mean() * 365 * 100),
        "net_annual_pct": float(net.mean() * 365 * 100),
        "sharpe_net": float(net.mean() / net.std() * np.sqrt(365)) if net.std() > 0 else None,
        "avg_turnover": float(t.mean()),
        "avg_names": float(np.isfinite(F).sum(axis=1).mean()),
        "days": int(ok.sum()),
        "first_half_net_annual_pct": float(net[:len(net) // 2].mean() * 365 * 100),
        "second_half_net_annual_pct": float(net[len(net) // 2:].mean() * 365 * 100),
    }
    res["FUNDING_LEVEL"] = {
        "mean_daily_pct": float(np.nanmean(F) * 100),
        "mean_annual_pct_if_held": float(np.nanmean(F) * 365 * 100),
        "cross_sectional_spread_daily_pct": float(np.nanmean(
            np.nanmax(F, axis=1) - np.nanmin(F, axis=1)) * 100),
    }
    return res


def main() -> int:
    syms = [str(s) for s in np.load(CORE, allow_pickle=True)["symbols"]]
    print(f"acquiring funding for {len(syms)} core symbols (public, read-only, no auth)")
    funding = acquire(syms)
    if not funding:
        print("no funding data acquired"); return 1
    print(f"acquired {len(funding)} symbols, "
          f"{sum(len(a) for a in funding.values()):,} records total")

    panel = to_daily_panel(funding)
    print(f"daily funding panel {panel['funding'].shape[1]} symbols x "
          f"{panel['funding'].shape[0]} days")
    res = screen(panel, None)

    fl = res["FUNDING_LEVEL"]
    print(f"\nfunding level: mean {fl['mean_daily_pct']:.5f}%/day "
          f"({fl['mean_annual_pct_if_held']:.1f}%/yr if held), "
          f"cross-sectional spread {fl['cross_sectional_spread_daily_pct']:.4f}%/day")
    p = res["PERSISTENCE"]
    print(f"persistence: cross-sectional day-to-day autocorrelation "
          f"{p['autocorr_cross_sectional_mean']:.4f} over {p['days']} days")
    c = res["CARRY"]
    print(f"\nCARRY  gross {c['gross_annual_pct']:+.2f}%/yr   net {c['net_annual_pct']:+.2f}%/yr"
          f"   Sharpe {(c['sharpe_net'] or 0):.3f}   turnover {c['avg_turnover']:.4f}/day"
          f"   names {c['avg_names']:.1f}")
    print(f"       halves {c['first_half_net_annual_pct']:+.2f}% -> "
          f"{c['second_half_net_annual_pct']:+.2f}%")

    OUT.write_text(json.dumps({
        "id": "G004-FUNDING-CARRY-SCREEN",
        "mission": "MISSION-12",
        "phase": "tournament phase one, screening only",
        "acquisition": "Binance fapi fundingRate, public read-only unauthenticated; no "
                       "credentials, no account, no orders, no mainnet trading surface",
        "split": "TRAIN-equivalent, screening. Cannot promote.",
        "cost_rule": "D-056: one-way 21bp, half of the conservative 42bp round trip",
        "results": res,
    }, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
