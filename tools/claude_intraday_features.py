"""Causal feature library built from the 15-minute panel.

Six families, twenty-four features. Three of the families cannot be computed from a
daily close at all, which is the entire reason for acquiring the intraday panel:

  ORDER FLOW      signed taker volume, its trend, average trade size, trade-count
                  acceleration. Never used as a predictor in this project.
  JUMPS           realised variance against bipower variation separates diffusive
                  volatility from jumps. A daily close cannot see the difference.
  INTRADAY SHAPE  the return inside the 00:30-04:30 execution window against the rest
                  of the day, and the last-hour reversal.

Causality is the one thing that cannot be got wrong here, so it is enforced by
construction: every feature for trade day t is built from daily aggregates of days
strictly before t. The book executes from the 00:30 bar of day t, so bars 0 and 1 of
day t are also legitimately available; they are deliberately NOT used, so that a
indexing mistake in the fresh-information path cannot contaminate the core result.
That 30 minutes of unexploited information is recorded rather than quietly taken.

The cross-sectional state is estimated from intraday returns rather than daily ones,
which is a large improvement in its own right: a 5-day correlation from 480 fifteen-
minute observations is better estimated than a 28-day correlation from 28 daily ones.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
INTRADAY = REPO / "data" / "derived" / "intraday" / "train_15m_panel.npz"
OUT = REPO / "data" / "derived" / "intraday" / "train_features.npz"

BARS = 96
EXEC_FIRST_BAR = 2       # 00:30 UTC, the first slice the engine routes through
EXEC_LAST_BAR = 18       # 04:30 UTC, exclusive
ANNUALIZE = 365.25

FEATURES = [
    # trend
    "MOM_1", "MOM_3", "MOM_7", "MOM_14", "MOM_28", "MOM_RA_14", "MOM_RA_28",
    # volatility
    "RV_1", "RV_5", "RV_20", "VOL_EXPAND", "VOL_OF_VOL", "RANGE_20",
    # jumps
    "JUMP_FRAC_20", "MAXABS_5",
    # order flow, new to this project
    "OFI_1", "OFI_5", "OFI_20", "OFI_TREND", "TRADE_SIZE_Z", "TRADE_COUNT_ACC",
    # volume and liquidity
    "VOL_ACC", "AMIHUD_20", "TURNOVER_LOG",
    # intraday shape
    "INTRADAY_REV_5", "EXEC_WINDOW_RET_5", "CLOSE_LOC_20",
]

STATES = ["MKT_VOL_20", "IDIO_DISP_5", "IDIO_DISP_20", "MKT_OFI_5", "XS_DISP_20",
          "VOL_EXPAND_MKT"]


def _last_finite(a: np.ndarray) -> np.ndarray:
    """Last finite value along the bar axis, per (day, symbol)."""
    ok = np.isfinite(a)
    idx = np.where(ok.any(axis=2), (BARS - 1) - np.argmax(ok[:, :, ::-1], axis=2), 0)
    out = np.take_along_axis(a, idx[:, :, None], axis=2)[:, :, 0]
    return np.where(ok.any(axis=2), out, np.nan)


def _first_finite(a: np.ndarray) -> np.ndarray:
    ok = np.isfinite(a)
    idx = np.where(ok.any(axis=2), np.argmax(ok, axis=2), 0)
    out = np.take_along_axis(a, idx[:, :, None], axis=2)[:, :, 0]
    return np.where(ok.any(axis=2), out, np.nan)


def daily_aggregates(panel: dict) -> dict:
    """Collapse (days, symbols, 96) into the daily statistics the features need."""
    close, high, low = panel["close"], panel["high"], panel["low"]
    qv, trades, tbq = panel["quote_volume"], panel["trades"], panel["taker_buy_quote"]

    with np.errstate(invalid="ignore", divide="ignore"):
        logret = np.log(close[:, :, 1:] / close[:, :, :-1])
    logret = np.where(np.isfinite(logret), logret, np.nan)

    n_bars = np.isfinite(close).sum(axis=2)
    live = n_bars >= BARS // 2      # half a day of bars or it is not a tradable day

    rv = np.nansum(logret ** 2, axis=2)
    # Bipower variation: the diffusive part. rv - bpv isolates the jump contribution.
    prod = np.abs(logret[:, :, 1:]) * np.abs(logret[:, :, :-1])
    bpv = (np.pi / 2.0) * np.nansum(prod, axis=2)
    maxabs = np.nanmax(np.where(np.isfinite(logret), np.abs(logret), -np.inf), axis=2)
    maxabs = np.where(np.isfinite(maxabs) & (maxabs > -np.inf), maxabs, np.nan)

    c = _last_finite(close)
    o = _first_finite(panel["open"])
    hi = np.nanmax(np.where(np.isfinite(high), high, -np.inf), axis=2)
    lo = np.nanmin(np.where(np.isfinite(low), low, np.inf), axis=2)
    hi = np.where(np.isfinite(hi) & (hi > -np.inf), hi, np.nan)
    lo = np.where(np.isfinite(lo) & (lo < np.inf), lo, np.nan)

    qv_d = np.nansum(qv, axis=2)
    tr_d = np.nansum(trades, axis=2)
    tbq_d = np.nansum(tbq, axis=2)

    ew_open = _first_finite(panel["open"][:, :, EXEC_FIRST_BAR:EXEC_LAST_BAR])
    ew_close = _last_finite(np.pad(close[:, :, EXEC_FIRST_BAR:EXEC_LAST_BAR],
                                   ((0, 0), (0, 0), (0, BARS - (EXEC_LAST_BAR - EXEC_FIRST_BAR))),
                                   constant_values=np.nan))
    last_open = _first_finite(np.pad(panel["open"][:, :, BARS - 4:],
                                     ((0, 0), (0, 0), (0, BARS - 4)), constant_values=np.nan))

    with np.errstate(invalid="ignore", divide="ignore"):
        out = {
            "close": np.where(live, c, np.nan),
            "open": np.where(live, o, np.nan),
            "high": np.where(live, hi, np.nan),
            "low": np.where(live, lo, np.nan),
            "qv": np.where(live & (qv_d > 0), qv_d, np.nan),
            "trades": np.where(live & (tr_d > 0), tr_d, np.nan),
            "rv": np.where(live, rv, np.nan),
            "bpv": np.where(live, bpv, np.nan),
            "maxabs": np.where(live, maxabs, np.nan),
            "ofi": np.where(live & (qv_d > 0), (2.0 * tbq_d - qv_d) / qv_d, np.nan),
            "exec_window_ret": np.where(live, ew_close / ew_open - 1.0, np.nan),
            "last_hour_ret": np.where(live, c / last_open - 1.0, np.nan),
            "live": live,
            "logret_bars": logret,
        }
    return out


def _roll_mean(a: np.ndarray, w: int) -> np.ndarray:
    """Trailing mean over w rows ENDING at the current row. Shifted by the caller."""
    n = a.shape[0]
    out = np.full_like(a, np.nan, dtype=np.float64)
    cs = np.nancumsum(np.where(np.isfinite(a), a, 0.0), axis=0)
    cn = np.cumsum(np.isfinite(a), axis=0)
    for t in range(w - 1, n):
        lo = t - w
        s = cs[t] - (cs[lo] if lo >= 0 else 0.0)
        c = cn[t] - (cn[lo] if lo >= 0 else 0)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[t] = np.where(c >= max(2, w // 2), s / np.maximum(c, 1), np.nan)
    return out


def build_features(panel: dict) -> tuple[np.ndarray, np.ndarray]:
    """(days, symbols, n_features) and (days, n_states). Row t uses days < t only."""
    agg = daily_aggregates(panel)
    n_days, n_sym = agg["close"].shape
    c, qv, tr = agg["close"], agg["qv"], agg["trades"]
    rv, bpv = agg["rv"], agg["bpv"]

    def lag(a, k=1):
        out = np.full_like(a, np.nan, dtype=np.float64)
        if k < a.shape[0]:
            out[k:] = a[:-k]
        return out

    with np.errstate(invalid="ignore", divide="ignore"):
        daily_ret = c / lag(c) - 1.0
        rv_1 = np.sqrt(np.maximum(rv, 0.0) * ANNUALIZE)
        rv_5 = np.sqrt(np.maximum(_roll_mean(rv, 5), 0.0) * ANNUALIZE)
        rv_20 = np.sqrt(np.maximum(_roll_mean(rv, 20), 0.0) * ANNUALIZE)
        rng = (agg["high"] - agg["low"]) / c
        jump = np.maximum(rv - bpv, 0.0) / np.where(rv > 0, rv, np.nan)
        amihud = np.abs(daily_ret) / qv
        size = np.log(qv / tr)

        feats = {
            "MOM_1": c / lag(c, 1) - 1.0,
            "MOM_3": c / lag(c, 3) - 1.0,
            "MOM_7": c / lag(c, 7) - 1.0,
            "MOM_14": c / lag(c, 14) - 1.0,
            "MOM_28": c / lag(c, 28) - 1.0,
            "MOM_RA_14": (c / lag(c, 14) - 1.0) / rv_20,
            "MOM_RA_28": (c / lag(c, 28) - 1.0) / rv_20,
            "RV_1": rv_1,
            "RV_5": rv_5,
            "RV_20": rv_20,
            "VOL_EXPAND": rv_5 / rv_20,
            "VOL_OF_VOL": np.sqrt(np.maximum(_roll_mean(rv ** 2, 20) - _roll_mean(rv, 20) ** 2, 0.0))
                          / np.where(_roll_mean(rv, 20) > 0, _roll_mean(rv, 20), np.nan),
            "RANGE_20": _roll_mean(rng, 20),
            "JUMP_FRAC_20": _roll_mean(jump, 20),
            "MAXABS_5": _roll_mean(agg["maxabs"], 5),
            "OFI_1": agg["ofi"],
            "OFI_5": _roll_mean(agg["ofi"], 5),
            "OFI_20": _roll_mean(agg["ofi"], 20),
            "OFI_TREND": _roll_mean(agg["ofi"], 5) - _roll_mean(agg["ofi"], 20),
            "TRADE_SIZE_Z": size - _roll_mean(size, 20),
            "TRADE_COUNT_ACC": _roll_mean(tr, 5) / _roll_mean(tr, 20),
            "VOL_ACC": _roll_mean(qv, 5) / _roll_mean(qv, 20),
            "AMIHUD_20": np.log(_roll_mean(amihud, 20)),
            "TURNOVER_LOG": np.log(_roll_mean(qv, 20)),
            "INTRADAY_REV_5": _roll_mean(agg["last_hour_ret"], 5),
            "EXEC_WINDOW_RET_5": _roll_mean(agg["exec_window_ret"], 5),
            "CLOSE_LOC_20": (c - _roll_mean(agg["low"], 20))
                            / np.where(_roll_mean(agg["high"], 20) - _roll_mean(agg["low"], 20) > 0,
                                       _roll_mean(agg["high"], 20) - _roll_mean(agg["low"], 20), np.nan),
        }

    # Every feature row is computed FROM day t and then shifted forward one day, so the
    # value used on trade day t is built only from data through the close of day t-1.
    X = np.full((n_days, n_sym, len(FEATURES)), np.nan, dtype=np.float32)
    for k, name in enumerate(FEATURES):
        X[1:, :, k] = feats[name][:-1]

    # ---- cross-sectional state, estimated from intraday returns -------------------
    logret = agg["logret_bars"]                       # (days, symbols, 95)
    market = np.nanmedian(np.where(np.isfinite(logret), logret, np.nan), axis=1)  # (days, 95)
    with np.errstate(invalid="ignore"):
        mkt_rv = np.nansum(market ** 2, axis=1)
    mkt_vol_20 = np.sqrt(np.maximum(_roll_mean(mkt_rv[:, None], 20)[:, 0], 0.0) * ANNUALIZE)

    disp_5 = np.full(n_days, np.nan)
    disp_20 = np.full(n_days, np.nan)
    for t in range(20, n_days):
        for w, dest in ((5, disp_5), (20, disp_20)):
            block = logret[t - w + 1:t + 1]                       # (w, sym, 95)
            flat = block.transpose(1, 0, 2).reshape(n_sym, -1)    # (sym, w*95)
            good = np.isfinite(flat).mean(axis=1) > 0.9
            if good.sum() < 6:
                continue
            m = flat[good]
            m = np.where(np.isfinite(m), m, 0.0)
            cm = np.corrcoef(m)
            dest[t] = 1.0 - float(np.nanmean(cm[np.triu_indices_from(cm, k=1)]))

    mkt_ofi_5 = _roll_mean(np.nanmean(agg["ofi"], axis=1)[:, None], 5)[:, 0]
    xs_disp_20 = _roll_mean(np.nanstd(np.where(np.isfinite(daily_ret), daily_ret, np.nan),
                                      axis=1)[:, None], 20)[:, 0]
    mkt_ve = np.sqrt(np.maximum(_roll_mean(mkt_rv[:, None], 5)[:, 0], 0.0)) / \
        np.where(mkt_vol_20 > 0, mkt_vol_20 / np.sqrt(ANNUALIZE), np.nan)

    raw_state = np.column_stack([mkt_vol_20, disp_5, disp_20, mkt_ofi_5, xs_disp_20, mkt_ve])
    S = np.full((n_days, len(STATES)), np.nan)
    S[1:] = raw_state[:-1]          # same one-day shift, same causality guarantee
    return X, S


def main() -> None:
    z = np.load(INTRADAY, allow_pickle=True)
    panel = {k: z[k] for k in z.files}
    print(f"intraday panel {panel['close'].shape}, "
          f"coverage {np.isfinite(panel['close']).mean():.4f}")

    X, S = build_features(panel)
    finite = np.isfinite(X)
    per_feature = finite.reshape(-1, X.shape[2]).mean(axis=0)
    np.savez_compressed(OUT, features=X, states=S, day_ms=panel["day_ms"],
                        symbols=panel["symbols"],
                        feature_names=np.array(FEATURES), state_names=np.array(STATES))
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()

    report = {
        "features_path": str(OUT.relative_to(REPO)),
        "features_sha256": digest,
        "shape": list(X.shape),
        "n_features": len(FEATURES),
        "coverage_by_feature": {n: round(float(v), 4) for n, v in zip(FEATURES, per_feature)},
        "state_coverage": {n: round(float(np.isfinite(S[:, k]).mean()), 4)
                           for k, n in enumerate(STATES)},
        "causality": "row t is built from daily aggregates of days strictly before t; bars 0 "
                     "and 1 of day t are causally available and deliberately unused",
    }
    print(json.dumps(report, indent=2))
    (OUT.parent / "train_features.manifest.json").write_text(
        json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
