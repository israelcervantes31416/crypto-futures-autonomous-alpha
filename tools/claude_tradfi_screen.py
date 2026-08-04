"""Are Binance's TradFi perpetuals liquid enough, and do they actually diversify crypto?

Binance USD-M runs 151 TRADIFI_PERPETUAL contracts -- 8 commodities, 131 US
equities, 7 Hong Kong, 3 Korean and 2 pre-market -- on the same venue, same margin
and same USDT settlement as the crypto book. That is the uncorrelated
diversification Lineage-023 looked for inside crypto and failed to find, and
cross-asset momentum carries decades of published out-of-sample evidence rather
than anything mined from this panel.

The obstacle is that almost all of their history sits inside the sealed 2026H1
window, so a momentum study is not possible without a human decision. Two things
can be measured right now from post-seal July 2026 data alone, and both can kill
the thesis without any gate:

  liquidity    can they carry the notional the candidate needs at all
  correlation  do they diversify crypto, or are they just crypto beta in disguise

If either fails there is nothing to ask for. Thirty-one days is short: liquidity
is reliable at that length, correlation is indicative and is reported as such.

Post-seal data only. The seal runs 2026-01-01 to 2026-07-01 exclusive and is not
touched here.
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
PANEL = REPO / "data" / "derived" / "universe" / "usdm_daily_forward_2026H2.npz"
UA = {"User-Agent": "claude-code-research/1.0"}
# Leg notional the candidate needs: capital * gross / (hold * legs * 2).
LEG_AT_100K = 100_000 * 0.5 / (5 * 4 * 2)
LEG_AT_1M = LEG_AT_100K * 10


def classify() -> dict[str, str]:
    url = "https://fapi.binance.com/fapi/v1/exchangeInfo"
    info = json.loads(urllib.request.urlopen(
        urllib.request.Request(url, headers=UA), timeout=60).read())
    out = {}
    for s in info["symbols"]:
        if s.get("quoteAsset") != "USDT":
            continue
        if s.get("contractType") == "TRADIFI_PERPETUAL":
            out[s["symbol"]] = s.get("underlyingType", "TRADFI")
        elif s.get("contractType") == "PERPETUAL":
            out[s["symbol"]] = "CRYPTO"
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    z = np.load(PANEL, allow_pickle=True)
    symbols = [str(s) for s in z["symbols"]]
    close, dvol = z["close"], z["quote_volume"]
    days = z["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    assert days.min() >= np.datetime64("2026-07-01"), "panel must be post-seal only"

    kind = classify()
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = close[1:] / close[:-1] - 1.0

    groups: dict[str, list[int]] = {}
    for j, s in enumerate(symbols):
        k = kind.get(s)
        if k:
            groups.setdefault(k, []).append(j)

    print(f"panel {days.min()} .. {days.max()}, {len(symbols)} symbols\n")
    print(f"{'class':12s} {'n':>4s} {'median daily $vol':>19s} {'p10 $vol':>14s} "
          f"{'leg@1m %':>9s} {'tradeable@1m':>13s}")
    rows = []
    for k in ("CRYPTO", "COMMODITY", "EQUITY", "HK_EQUITY", "KR_EQUITY", "PREMARKET"):
        idx = groups.get(k, [])
        if not idx:
            continue
        med = np.nanmedian(dvol[:, idx], axis=0)
        med = med[np.isfinite(med) & (med > 0)]
        if med.size == 0:
            continue
        # A 2% participation cap means the day must print 50x the leg notional.
        tradeable = int((med >= LEG_AT_1M * 50).sum())
        rows.append({"class": k, "n": int(med.size),
                     "median_daily_dollar_volume": float(np.median(med)),
                     "p10_daily_dollar_volume": float(np.percentile(med, 10)),
                     "tradeable_at_1m": tradeable})
        print(f"{k:12s} {med.size:4d} {np.median(med):19,.0f} {np.percentile(med, 10):14,.0f} "
              f"{LEG_AT_1M/np.median(med)*100:8.3f}% {tradeable:6d}/{med.size:<6d}")

    print(f"\nleg notional needed: ${LEG_AT_100K:,.0f} at $100k, ${LEG_AT_1M:,.0f} at $1m")

    # Correlation of each TradFi class against the crypto market factor.
    crypto_idx = groups.get("CRYPTO", [])
    with np.errstate(invalid="ignore"):
        crypto_factor = np.nanmean(np.where(np.isfinite(ret[:, crypto_idx]),
                                            ret[:, crypto_idx], np.nan), axis=1)
    print("\ncorrelation of daily returns with the equal-weighted crypto factor")
    print(f"{'class':12s} {'n':>4s} {'median rho':>11s} {'p90 |rho|':>10s} {'share |rho|>0.5':>16s}")
    cors = {}
    for k, idx in groups.items():
        vals = []
        for j in idx:
            r = ret[:, j]
            ok = np.isfinite(r) & np.isfinite(crypto_factor)
            if ok.sum() >= 15 and r[ok].std() > 0 and crypto_factor[ok].std() > 0:
                vals.append(float(np.corrcoef(r[ok], crypto_factor[ok])[0, 1]))
        if not vals:
            continue
        v = np.array(vals)
        cors[k] = {"n": int(v.size), "median_rho": float(np.median(v)),
                   "p90_abs_rho": float(np.percentile(np.abs(v), 90)),
                   "share_abs_rho_gt_half": float((np.abs(v) > 0.5).mean())}
        print(f"{k:12s} {v.size:4d} {np.median(v):11.3f} {np.percentile(np.abs(v), 90):10.3f} "
              f"{(np.abs(v) > 0.5).mean()*100:15.1f}%")

    print("\nA class that is liquid enough AND has low correlation to the crypto factor is")
    print("genuine diversification. High correlation would make it crypto beta in disguise,")
    print("and thin volume would make it untradeable regardless of correlation.")

    if args.out:
        Path(args.out).write_text(json.dumps(
            {"window": [str(days.min()), str(days.max())],
             "leg_notional_100k": LEG_AT_100K, "leg_notional_1m": LEG_AT_1M,
             "liquidity": rows, "correlation_with_crypto_factor": cors,
             "note": "post-seal July 2026 only; 31 days makes liquidity reliable and "
                     "correlation indicative"}, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
