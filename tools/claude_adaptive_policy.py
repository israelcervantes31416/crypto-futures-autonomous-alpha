"""Learn the state-to-action policy online instead of reading a table off the full sample.

Lineage-028 showed the state changes the optimal policy, but its 3/10/flat table was
read off the WHOLE sample and then applied to that same sample. That is the same
class of contamination as every prior overlay, and it caps how much can be believed.

This does the honest version. At every rebalance the policy is re-fit using only
days strictly before t, and applied forward. Nothing about the future enters the
action choice, so out-of-sample performance is out-of-sample for the *procedure*,
not merely for one hand-picked parameter. A hand table can be lucky; a procedure
that keeps working as it re-fits is much harder to fake.

Three deliberate design choices:

  The decision criterion is per-day edge NET of turnover. A hold of h pays roughly
  one round trip per h days, so cost enters as cost_bps/h. Lineage-027 chose hold 1
  on gross edge alone and lost money at $1m; this criterion would have rejected it
  without needing the failure.

  States are built from interactions, not levels alone -- dispersion crossed with
  volatility -- because that is where the earlier map found a sign flip that neither
  variable showed on its own.

  Actions cover standing flat. A policy that cannot choose to not trade cannot
  express the strongest finding this project has.

Everything is replayed through the full engine, never a proxy: the proxy
undercharges turnover and hold is the action being chosen.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claude_l021_independent_replay import (
    ANNUALIZATION_DAYS, LEGS_PER_SIDE, RISK_WINDOW_DAYS, load_panel,
)

LOOKBACK = 14
ACTION_HOLDS = [0, 2, 3, 5, 10, 21]
COST_BPS_ROUND_TRIP = 2 * (5.5 + 1.0 + 1.5)
MIN_OBS_PER_STATE = 40
SPLIT_DATE = np.datetime64("2023-01-01")


def state_features(panel: dict) -> tuple[np.ndarray, np.ndarray]:
    """Causal dispersion and volatility, each as a trailing percentile rank."""
    close, member = panel["close"], panel["membership"]
    n_days = close.shape[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        ret1 = close / np.roll(close, 1, axis=0) - 1.0
        logret = np.log(close / np.roll(close, 1, axis=0))
    ret1[0] = np.nan
    logret[0] = np.nan
    market = np.nanmedian(np.where(member & np.isfinite(logret), logret, np.nan), axis=1)

    idio = np.full(n_days, np.nan)
    mvol = np.full(n_days, np.nan)
    for t in range(RISK_WINDOW_DAYS + 2, n_days):
        s = t - 1
        elig = np.nonzero(member[t])[0]
        if elig.size >= 6:
            blk = ret1[s - RISK_WINDOW_DAYS + 1:s + 1][:, elig]
            good = np.isfinite(blk).all(axis=0)
            if good.sum() >= 6:
                cm = np.corrcoef(blk[:, good].T)
                idio[t] = 1.0 - float(np.nanmean(cm[np.triu_indices_from(cm, k=1)]))
        win = market[s - RISK_WINDOW_DAYS + 1:s + 1]
        if np.isfinite(win).all():
            mvol[t] = float(np.std(win, ddof=1) * np.sqrt(ANNUALIZATION_DAYS))
    return idio, mvol


def trailing_rank(raw: np.ndarray, window: int) -> np.ndarray:
    out = np.full_like(raw, np.nan)
    for t in range(window, len(raw)):
        hist = raw[t - window:t]
        hist = hist[np.isfinite(hist)]
        if hist.size >= window // 4 and np.isfinite(raw[t]):
            out[t] = float((hist <= raw[t]).mean())
    return out


def realised_spreads(panel: dict) -> dict[int, np.ndarray]:
    """Forward tail spread at every candidate hold, indexed by entry day."""
    close, member = panel["close"], panel["membership"]
    px = panel["execution_open"][:, :, 0]
    px = np.where(np.isfinite(px) & (px > 0), px, np.nan)
    n_days = close.shape[0]
    out = {h: np.full(n_days, np.nan) for h in ACTION_HOLDS if h > 0}
    for t in range(LOOKBACK + 1, n_days - max(ACTION_HOLDS)):
        s = t - 1
        with np.errstate(invalid="ignore", divide="ignore"):
            mom = close[s] / close[s - LOOKBACK] - 1.0
        ok = member[t] & np.isfinite(mom) & np.isfinite(px[t])
        idx = np.nonzero(ok)[0]
        if idx.size < 2 * LEGS_PER_SIDE:
            continue
        order = idx[np.argsort(mom[idx], kind="stable")]
        top, bot = order[-LEGS_PER_SIDE:], order[:LEGS_PER_SIDE]
        for h in out:
            with np.errstate(invalid="ignore", divide="ignore"):
                fwd = px[t + h] / px[t] - 1.0
            v = float(np.nanmean(fwd[top]) - np.nanmean(fwd[bot]))
            if np.isfinite(v):
                out[h][t] = v
    return out


def fit_policy(panel: dict, n_buckets: int, fit_window: int | None,
               rank_window: int, refit_every: int) -> tuple[np.ndarray, dict]:
    """Per-day hold chosen from trailing data only. Returns hold[t] and diagnostics."""
    idio_raw, mvol_raw = state_features(panel)
    idio = trailing_rank(idio_raw, rank_window)
    mvol = trailing_rank(mvol_raw, rank_window)
    spreads = realised_spreads(panel)
    n_days = len(idio)

    edges = np.linspace(0, 1, n_buckets + 1)[1:-1]
    def bucket(v):
        return int(np.searchsorted(edges, v, side="right")) if np.isfinite(v) else -1

    states = np.full(n_days, -1)
    for t in range(n_days):
        bi, bm = bucket(idio[t]), bucket(mvol[t])
        if bi >= 0 and bm >= 0:
            states[t] = bi * n_buckets + bm

    hold = np.zeros(n_days, dtype=int)
    chosen_log: dict[str, dict[str, int]] = {}
    current: dict[int, int] = {}
    for t in range(n_days):
        if t % refit_every == 0:
            lo = 0 if fit_window is None else max(0, t - fit_window)
            current = {}
            for s in set(states[lo:t]):
                if s < 0:
                    continue
                sel = np.nonzero(states[lo:t] == s)[0] + lo
                if sel.size < MIN_OBS_PER_STATE:
                    continue
                best_h, best_net = 0, 0.0
                for h in ACTION_HOLDS:
                    if h == 0:
                        continue
                    # Only entries whose full horizon resolved before t are usable.
                    usable = sel[sel + h < t]
                    vals = spreads[h][usable]
                    vals = vals[np.isfinite(vals)]
                    if vals.size < MIN_OBS_PER_STATE // 2:
                        continue
                    # Per day of exposure, net of one round trip per h days.
                    net = vals.mean() * 1e4 / h - COST_BPS_ROUND_TRIP / h
                    if net > best_net:
                        best_h, best_net = h, net
                current[s] = best_h
        s = states[t]
        hold[t] = current.get(s, 0) if s >= 0 else 0
        if t % refit_every == 0:
            chosen_log[str(t)] = {str(k): v for k, v in sorted(current.items())}
    return hold, {"states": states, "policy_log": chosen_log,
                  "hold_distribution": {str(h): int((hold == h).sum()) for h in ACTION_HOLDS}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--dump-holds", default=None)
    args = ap.parse_args()

    panel = load_panel()
    print(f"action ladder {ACTION_HOLDS}, cost {COST_BPS_ROUND_TRIP:.0f} bp per round trip")
    print("policy is re-fit on trailing data only and applied forward\n")

    VARIANTS = [
        {"n_buckets": 2, "fit_window": None, "rank_window": 252, "refit_every": 21},
        {"n_buckets": 3, "fit_window": None, "rank_window": 252, "refit_every": 21},
        {"n_buckets": 3, "fit_window": 504, "rank_window": 252, "refit_every": 21},
        {"n_buckets": 3, "fit_window": None, "rank_window": 252, "refit_every": 63},
        {"n_buckets": 2, "fit_window": 504, "rank_window": 252, "refit_every": 21},
    ]
    out = {}
    holds_by_variant = {}
    for v in VARIANTS:
        hold, diag = fit_policy(panel, **v)
        key = (f"buckets{v['n_buckets']}_fit{v['fit_window'] or 'expanding'}"
               f"_refit{v['refit_every']}")
        holds_by_variant[key] = hold
        out[key] = {"config": v, "hold_distribution": diag["hold_distribution"]}
        print(f"{key:38s} holds {diag['hold_distribution']}")

    if args.dump_holds:
        np.savez_compressed(args.dump_holds, **holds_by_variant)
    if args.out:
        Path(args.out).write_text(json.dumps(out, indent=2, sort_keys=True), encoding="utf-8")
    print("\nPolicies emitted. Replay them through the full engine to price them;")
    print("a proxy would undercharge turnover and hold is the action being chosen.")


if __name__ == "__main__":
    main()
