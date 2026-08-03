"""Did 2023 earn more because the signal was better, or because the book was bigger?

The Lineage-021 overlay is a binary switch: gross runs at 50% of capital below
60% annualised market volatility and at 12.5% above it. If low-volatility years
sit mostly on the risk-on side, the overlay itself manufactures a 4x swing in
deployed capital across years -- and the observed 53% PnL share of 2023 would be
an exposure artefact rather than an alpha fact.

Decomposes realised PnL per year into deployed exposure and return on that
exposure. TRAIN only, measurement only, nothing fitted or promoted.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import (
    ANNUALIZATION_DAYS,
    RISK_THRESHOLD_ANNUAL_VOL,
    Scenario,
    load_panel,
    market_volatility_series,
    run,
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    panel = load_panel()
    vol = market_volatility_series(panel)
    result = run(panel, Scenario("BASELINE_100K"))
    daily = result["_daily_pnl"]
    days = result["_days"]
    cap = result["capital"]

    n_all = len(panel["day_ms"])
    start = n_all - len(daily)
    vol_scored = vol[start:]

    dates = days.astype("datetime64[ms]").astype("datetime64[D]")
    years = dates.astype("datetime64[Y]").astype(int) + 1970

    # Deployed gross is the overlay multiplier times the nominal 50% book.
    risk_off = np.isfinite(vol_scored) & (vol_scored > RISK_THRESHOLD_ANNUAL_VOL)
    multiplier = np.where(risk_off, 0.25, 1.0)
    deployed = multiplier * 0.5 * cap

    rows = []
    for y in sorted(set(years.tolist())):
        m = years == y
        pnl = float(daily[m].sum())
        exposure = float(deployed[m].mean())
        exposure_days = float(deployed[m].sum())
        rows.append(
            {
                "year": int(y),
                "days": int(m.sum()),
                "pnl": pnl,
                "pnl_share": pnl / float(daily.sum()),
                "risk_off_share": float(risk_off[m].mean()),
                "mean_deployed_gross": exposure,
                "mean_market_vol": float(np.nanmean(vol_scored[m])),
                # Return earned per dollar of exposure actually carried.
                "return_on_exposure_annualized": pnl / exposure_days * ANNUALIZATION_DAYS,
            }
        )

    print(
        f"{'year':>6s} {'days':>5s} {'pnl':>10s} {'share':>7s} {'risk-off':>9s} "
        f"{'gross$':>9s} {'mkt vol':>8s} {'ret/exposure':>13s}"
    )
    for r in rows:
        print(
            f"{r['year']:6d} {r['days']:5d} {r['pnl']:10,.0f} {r['pnl_share']*100:6.1f}% "
            f"{r['risk_off_share']*100:8.1f}% {r['mean_deployed_gross']:9,.0f} "
            f"{r['mean_market_vol']*100:7.1f}% {r['return_on_exposure_annualized']*100:12.2f}%"
        )

    roe = np.array([r["return_on_exposure_annualized"] for r in rows])
    shares = np.array([r["pnl_share"] for r in rows])
    gross = np.array([r["mean_deployed_gross"] for r in rows])
    print(
        f"\nPnL share spread          {shares.max()/max(shares.min(), 1e-9):6.2f}x"
        f"\nDeployed gross spread     {gross.max()/gross.min():6.2f}x"
        f"\nReturn-on-exposure spread {roe.max()/max(roe.min(), 1e-9):6.2f}x"
    )
    print(
        "\nIf deployed-gross spread explains most of the PnL-share spread, the "
        "concentration is an exposure artefact of the binary overlay, not alpha."
    )

    payload = {"by_year": rows, "note": "measurement only; nothing fitted or promoted"}
    if args.out:
        Path(args.out).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
