"""Lineage-033 stage 3: the test the mechanism named. Do FIXED-percent barriers truncate?

Stage 2 found that barriers scaled in units of trailing volatility are correct for keeping
first-passage labels balanced across regimes and wrong for testing tail truncation: a
2-sigma stop is loosest exactly when volatility is highest, so the loss distribution in
PERCENT terms is not truncated at all. The worst campaign lost 13.63% of notional, which is
2 sigma of a 6.8%-volatility day.

That names one test precisely. A FIXED-percent stop truncates the percent tail by
construction. Whether that truncation is worth what it costs in whipsaw is an empirical
question with a known failure mode: in a downtrend a fixed stop with next-day re-entry gets
chopped repeatedly, paying cost each time.

No model. No fitting. Always-on long, exit on barrier or timeout, re-enter when flat. Five
configurations declared here before running, four symmetric-ish and one with a 2:1
reward-to-risk shape. Compared against the same benchmarks at the same drawdown budget.

Reads only TRAIN. No sealed split, no credentials, no network.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import claude_l021_independent_replay as rep  # noqa: E402
from claude_l029_dispersion_conditional_overlay import (  # noqa: E402
    DRAWDOWN_BUDGET, SEED, bootstrap_p95_drawdown,
)
from claude_l032_btc_directional import beta_alpha, metrics  # noqa: E402
from claude_l033_barrier_engine import CAPITAL, EXPOSURE_LADDER, run_campaigns, summarise  # noqa: E402
from claude_l033_barrier_events import (  # noqa: E402
    WALK_FORWARD_SPLIT, daily_bars, label_barriers, trailing_daily_vol,
)

INTRADAY = REPO / "data" / "derived" / "intraday" / "train_15m_panel.npz"
OUT = REPO / "artifacts" / "results" / "m03_lineage_033_fixed_percent_barriers.json"
SYMBOL = "BTCUSDT"
HORIZON = 10

# Declared before running. Percentages of entry price, not multiples of volatility.
GRID = [
    {"name": "FIXED_3pct_3pct", "up": 0.03, "down": 0.03},
    {"name": "FIXED_5pct_5pct", "up": 0.05, "down": 0.05},
    {"name": "FIXED_8pct_8pct", "up": 0.08, "down": 0.08},
    {"name": "FIXED_12pct_12pct", "up": 0.12, "down": 0.12},
    {"name": "FIXED_10pct_5pct_2to1", "up": 0.10, "down": 0.05},
]


def main() -> None:
    z = np.load(INTRADAY, allow_pickle=True)
    panel = {k: z[k] for k in z.files}
    bars = daily_bars(panel, SYMBOL)
    real_vol = trailing_daily_vol(bars["daily_close"])
    dates = panel["day_ms"].astype("datetime64[ms]").astype("datetime64[D]")
    n = bars["high"].shape[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        btc_ret = bars["daily_close"] / np.roll(bars["daily_close"], 1) - 1.0
    btc_ret[0] = np.nan

    # Start where stage 2's scored window started, so the comparison is like for like.
    first = int(np.argmax(np.isfinite(real_vol))) + 64
    scored = slice(first, n)
    early = dates[scored] < WALK_FORWARD_SPLIT
    rng = np.random.default_rng(SEED)
    print(f"BTC mean trailing daily vol {np.nanmean(real_vol)*100:.2f}%, so a fixed 5% barrier "
          f"is about {0.05/np.nanmean(real_vol):.2f} sigma on an average day")
    print(f"scored window from {dates[first]}\n")

    results = {}
    for cfg in GRID:
        # A constant "vol" array turns the multiplier machinery into fixed percentages
        # without duplicating the path-walking logic.
        const = np.full(n, 1.0)
        valid_from = np.isfinite(bars["daily_close"]) & np.isfinite(bars["open"][:, 2])
        const = np.where(valid_from, 1.0, np.nan)
        lab = label_barriers(bars, const, cfg["up"], cfg["down"], HORIZON)
        v = lab["valid"]
        lb = lab["label"][v]
        entries = v.copy()
        side = np.where(v, 1, 0)

        rows, best = [], None
        for e in EXPOSURE_LADDER:
            res = run_campaigns(bars, const, entries, side, cfg["up"], cfg["down"], HORIZON, e)
            pnl = res["daily_pnl"][scored]
            boot = bootstrap_p95_drawdown(pnl, CAPITAL, rng)
            m = metrics(pnl)
            row = {**m, **boot, **summarise(res, pnl, e),
                   "within_budget_at_p95": bool(boot["boot_p95"] <= DRAWDOWN_BUDGET)}
            rows.append(row)
            if row["within_budget_at_p95"]:
                best = (e, res, pnl, row)

        entry = {"config": cfg, "ladder": rows,
                 "unconditional": {"n": int(v.sum()),
                                   "p_up_first": float((lb == 1).mean()) if lb.size else None,
                                   "p_down_first": float((lb == -1).mean()) if lb.size else None,
                                   "p_timeout": float((lb == 0).mean()) if lb.size else None,
                                   "barrier_in_sigma_on_average_day":
                                       float(cfg["down"] / np.nanmean(real_vol))}}
        if best is None:
            entry["operating_point"] = None
            print(f"{cfg['name']:24s} no exposure fits the drawdown budget")
        else:
            e, res, pnl, row = best
            ba = beta_alpha(pnl, btc_ret[scored])
            entry["operating_point"] = {**row, "beta_alpha": ba,
                                       "windows": {"in_2020_22": metrics(pnl[early]),
                                                   "out_2023_24": metrics(pnl[~early])}}
            print(f"{cfg['name']:24s} exp {e:.2f} -> ann {row['annualized_return']*100:6.2f}%  "
                  f"sharpe {row['daily_sharpe']:5.3f}  p95DD {row['boot_p95']*100:5.2f}%  "
                  f"ret/p95 {row['annualized_return']/row['boot_p95']:.3f}  "
                  f"alpha {ba.get('alpha_annualized_fraction', float('nan'))*100:+.2f}%/yr "
                  f"(t {ba.get('alpha_t_stat', float('nan')):+.2f})")
            print(f"{'':24s} campaigns {row['campaigns']:4d}  win {row['win_rate']:.3f}  "
                  f"held {row['mean_days_held']:.2f}d  worst {row['worst_campaign_return_on_notional']*100:+.2f}%  "
                  f"exits {row['exit_reasons']}")
        results[cfg["name"]] = entry

    payload = {
        "lineage": "M03-LINEAGE-033-BARRIER-EVENTS",
        "stage": "3_fixed_percent_barriers",
        "hypothesis_being_tested": "a fixed-percent stop truncates the percent loss tail by "
                                   "construction, which a volatility-scaled stop does not. Is the "
                                   "truncation worth the whipsaw it costs?",
        "known_failure_mode_declared_before_running": "in a downtrend a fixed stop with next-day "
                                                      "re-entry is chopped repeatedly, paying cost "
                                                      "each time. The 2022 bear market is the test.",
        "no_model_no_fitting": "always-on long, exit on barrier or timeout, re-enter when flat",
        "benchmarks_from_lineage_032": {
            "buy_and_hold_perp": {"annualized": 0.0116, "p95_dd": 0.0704, "return_per_p95": 0.165},
            "trend_long_flat_100d": {"annualized": 0.0295, "p95_dd": 0.0965, "return_per_p95": 0.306},
            "vol_scaled_2sigma_stage_2": {"annualized": 0.0108, "p95_dd": 0.0724,
                                          "return_per_p95": 0.150}},
        "funding_omission_declared": "funding is not modelled, which flatters a long book",
        "configurations": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
