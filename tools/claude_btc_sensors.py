"""BTC feature library: execution universe of one, information universe of forty.

The mandate's structural instruction, implemented literally:

  EXECUTION UNIVERSE    BTCUSDT, then ETHUSDT. Only these are ever traded.
  INFORMATION UNIVERSE  the full liquid crypto panel, used only as causal SENSORS of
                        BTC's state -- breadth, dispersion, correlation, rotation,
                        lead-lag, volume share, aggregate order flow, aggregate funding.

Nothing here reduces Lineage-028 to BTC. A cross-sectional rank has no meaning with one
instrument, so the architecture is a time-series and microstructure one from the start.

Four feature families, all causal by construction -- row t uses data strictly before day
t, so the 00:30 execution on day t may consume everything through the 23:45 close of t-1.

  A  BTC's own time series: multi-horizon returns, realised and jump variance, range,
     cycle position, autocorrelation, and its own order flow
  B  information-universe sensors: breadth, dispersion, correlation, rotation, lead-lag,
     BTC volume share, market order flow, aggregate funding
  C  positioning and basis: open interest and its divergence from price, top-trader
     long/short against the crowd, taker volume ratio, funding, premium index
  D  targets: forward return, realised volatility, and favourable/adverse excursion at
     six horizons -- because the mandate asks for a distribution, not a direction

Standardisation is causal in TIME rather than across a cross-section: there is no
cross-section with one instrument, so each feature is z-scored against its own expanding
history only. Features that do not exist yet -- `metrics` begins in late 2020 -- are set
to the mean AFTER standardisation, which encodes "no information" rather than imputing a
value, and an availability mask is returned so the model can be held to it.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from alpha_engine.shared_data import binance_um_path  # noqa: E402

INTRADAY = REPO / "data" / "derived" / "intraday" / "train_15m_panel.npz"
OUT = REPO / "data" / "derived" / "btc_sensors" / "btc_features.npz"

EXECUTION_UNIVERSE = ["BTCUSDT", "ETHUSDT"]
HORIZONS = [1, 2, 3, 5, 10, 21]
ANNUALIZE = 365.25
BARS = 96
MIN_STANDARDISE_HISTORY = 252

FAMILY_A = [
    "RET_1", "RET_2", "RET_3", "RET_5", "RET_10", "RET_21", "RET_63",
    "RV_1", "RV_5", "RV_21", "VOL_EXPAND", "VOL_OF_VOL", "JUMP_FRAC_21",
    "MAXABS_5", "RANGE_5", "RANGE_21", "CLOSE_LOC_21", "DD_FROM_HIGH_63",
    "DIST_MA_21", "DIST_MA_63", "AC1_21", "SKEW_21",
    "OFI_1", "OFI_5", "OFI_21", "OFI_TREND", "TRADE_SIZE_Z", "TRADE_COUNT_ACC",
    "AMIHUD_21",
]
FAMILY_B = [
    "BREADTH_MA21", "BREADTH_POS_5", "XS_DISP_5", "XS_DISP_21", "MEAN_CORR_21",
    "BTC_RANK_5", "BTC_VOL_SHARE", "ALT_LEAD_1", "ALT_LEAD_3", "ALT_MINUS_BTC_5",
    "MKT_OFI_5", "UNIVERSE_VOL_ACC", "XS_FUNDING_MEAN_5",
]
FAMILY_C = [
    "FUNDING_1", "FUNDING_5", "FUNDING_21", "FUNDING_Z",
    "OI_CHG_1", "OI_CHG_5", "OI_VALUE_Z", "OI_PRICE_DIVERGENCE_5",
    "TOPTRADER_LS", "TOPTRADER_LS_Z", "TOPTRADER_MINUS_CROWD", "TAKER_LS_VOL_5",
    "BASIS_1", "BASIS_5", "BASIS_21", "BASIS_Z", "BASIS_CHG_5",
]
FEATURES = FAMILY_A + FAMILY_B + FAMILY_C
FAMILY_OF = ({f: "A_btc_timeseries" for f in FAMILY_A}
             | {f: "B_information_universe" for f in FAMILY_B}
             | {f: "C_positioning_and_basis" for f in FAMILY_C})


# --------------------------------------------------------------------------- helpers
def roll(a: np.ndarray, w: int, fn) -> np.ndarray:
    """Trailing window ENDING at the current row, inclusive. Caller shifts for causality."""
    n = a.shape[0]
    out = np.full(n, np.nan)
    for t in range(w - 1, n):
        seg = a[t - w + 1:t + 1]
        seg = seg[np.isfinite(seg)]
        if seg.size >= max(2, w // 2):
            out[t] = fn(seg)
    return out


def lag(a: np.ndarray, k: int = 1) -> np.ndarray:
    out = np.full_like(a, np.nan, dtype=np.float64)
    if k < a.shape[0]:
        out[k:] = a[:-k]
    return out


def causal_z(x: np.ndarray, min_history: int = MIN_STANDARDISE_HISTORY) -> np.ndarray:
    """Z-score against the feature's OWN expanding history, prior days only."""
    n = x.shape[0]
    out = np.full(n, np.nan)
    csum = np.nancumsum(np.where(np.isfinite(x), x, 0.0))
    csq = np.nancumsum(np.where(np.isfinite(x), x * x, 0.0))
    cnt = np.cumsum(np.isfinite(x))
    for t in range(n):
        if t == 0 or not np.isfinite(x[t]):
            continue
        k = cnt[t - 1]
        if k < min_history:
            continue
        mean = csum[t - 1] / k
        var = max(csq[t - 1] / k - mean * mean, 0.0)
        sd = np.sqrt(var)
        if sd > 1e-12:
            out[t] = np.clip((x[t] - mean) / sd, -4.0, 4.0)
    return out


def _read_csv(path: Path, has_header: bool) -> list[list[str]]:
    rows = []
    with path.open(encoding="utf-8") as fh:
        for i, row in enumerate(csv.reader(fh)):
            if not row:
                continue
            if i == 0 and has_header and not row[0][:1].isdigit():
                continue
            rows.append(row)
    return rows


def _ms(value: str) -> int:
    """Binance stamps some archives in ms, some in us, some as datetime strings."""
    v = value.strip()
    if v and v[0].isdigit() and ":" not in v:
        n = int(float(v))
        return n // 1000 if n > 1e15 else n
    return int(np.datetime64(v.replace(" ", "T"), "ms").astype("int64"))


# ------------------------------------------------------------------ sensor ingestion
def load_metrics(symbol: str, day_ms: np.ndarray) -> dict[str, np.ndarray]:
    """Daily last-observation of open interest and the three positioning ratios."""
    n = day_ms.shape[0]
    fields = ["oi", "oi_value", "tt_count_ls", "tt_sum_ls", "crowd_count_ls", "taker_ls"]
    acc = {f: np.full(n, np.nan) for f in fields}
    folder = binance_um_path("metrics", "5m", "normalized_csv") / symbol
    if not folder.exists():
        return acc
    day0 = int(day_ms[0])
    buckets: dict[int, list[list[float]]] = {}
    for path in sorted(folder.glob("*.csv")):
        for row in _read_csv(path, True):
            try:
                t = _ms(row[0])
                vals = [float(row[2]), float(row[3]), float(row[4]),
                        float(row[5]), float(row[6]), float(row[7])]
            except (ValueError, IndexError):
                continue
            di = (t - day0) // 86_400_000
            if 0 <= di < n:
                buckets.setdefault(int(di), []).append(vals)
    for di, rows in buckets.items():
        arr = np.array(rows)
        # Last observation of the day: what a decision on day di+1 could know.
        for k, f in enumerate(fields):
            col = arr[:, k]
            col = col[np.isfinite(col)]
            if col.size:
                acc[f][di] = col[-1]
    return acc


def load_funding(symbol: str, day_ms: np.ndarray) -> np.ndarray:
    """Daily sum of realised 8-hourly funding. Positive means longs pay."""
    n = day_ms.shape[0]
    out = np.full(n, np.nan)
    folder = binance_um_path("fundingRate", "native", "normalized_csv") / symbol
    if not folder.exists():
        return out
    day0 = int(day_ms[0])
    acc: dict[int, float] = {}
    for path in sorted(folder.glob("*.csv")):
        for row in _read_csv(path, True):
            try:
                t, rate = _ms(row[0]), float(row[2])
            except (ValueError, IndexError):
                continue
            di = (t - day0) // 86_400_000
            if 0 <= di < n:
                acc[int(di)] = acc.get(int(di), 0.0) + rate
    for di, v in acc.items():
        out[di] = v
    return out


def load_basis(symbol: str, day_ms: np.ndarray) -> np.ndarray:
    """Daily mean premium index: perpetual mark against the spot index."""
    n = day_ms.shape[0]
    out = np.full(n, np.nan)
    folder = binance_um_path("premiumIndexKlines", "1h", "normalized_csv") / symbol
    if not folder.exists():
        return out
    day0 = int(day_ms[0])
    acc: dict[int, list[float]] = {}
    for path in sorted(folder.glob("*.csv")):
        for row in _read_csv(path, False):
            try:
                t, close = _ms(row[0]), float(row[4])
            except (ValueError, IndexError):
                continue
            di = (t - day0) // 86_400_000
            if 0 <= di < n:
                acc.setdefault(int(di), []).append(close)
    for di, vals in acc.items():
        out[di] = float(np.mean(vals))
    return out


# ------------------------------------------------------------------- daily aggregates
def daily_from_intraday(panel: dict) -> dict:
    """Per-symbol daily aggregates, including the intraday-only quantities."""
    close, high, low = panel["close"], panel["high"], panel["low"]
    qv, trades, tbq = panel["quote_volume"], panel["trades"], panel["taker_buy_quote"]
    with np.errstate(invalid="ignore", divide="ignore"):
        lr = np.log(close[:, :, 1:] / close[:, :, :-1])
    lr = np.where(np.isfinite(lr), lr, np.nan)

    ok = np.isfinite(close)
    live = ok.sum(axis=2) >= BARS // 2
    idx_last = np.where(ok.any(axis=2), (BARS - 1) - np.argmax(ok[:, :, ::-1], axis=2), 0)
    c = np.take_along_axis(close, idx_last[:, :, None], axis=2)[:, :, 0]
    c = np.where(live, c, np.nan)

    hi = np.nanmax(np.where(np.isfinite(high), high, -np.inf), axis=2)
    lo = np.nanmin(np.where(np.isfinite(low), low, np.inf), axis=2)
    hi = np.where(live & np.isfinite(hi) & (hi > -np.inf), hi, np.nan)
    lo = np.where(live & np.isfinite(lo) & (lo < np.inf), lo, np.nan)

    rv = np.where(live, np.nansum(lr ** 2, axis=2), np.nan)
    bpv = np.where(live, (np.pi / 2) * np.nansum(np.abs(lr[:, :, 1:]) * np.abs(lr[:, :, :-1]),
                                                 axis=2), np.nan)
    ma = np.nanmax(np.where(np.isfinite(lr), np.abs(lr), -np.inf), axis=2)
    ma = np.where(live & np.isfinite(ma) & (ma > -np.inf), ma, np.nan)
    qvd = np.where(live, np.nansum(qv, axis=2), np.nan)
    trd = np.where(live, np.nansum(trades, axis=2), np.nan)
    tbqd = np.nansum(tbq, axis=2)
    with np.errstate(invalid="ignore", divide="ignore"):
        ofi = np.where(live & (qvd > 0), (2.0 * tbqd - qvd) / qvd, np.nan)
    return {"close": c, "high": hi, "low": lo, "rv": rv, "bpv": bpv, "maxabs": ma,
            "qv": qvd, "trades": trd, "ofi": ofi, "live": live}


def build(symbol: str, panel: dict, agg: dict, funding_panel: np.ndarray | None) -> dict:
    """The full causal feature matrix for one execution-universe symbol."""
    symbols = [str(s) for s in panel["symbols"]]
    j = symbols.index(symbol)
    day_ms = panel["day_ms"]
    n = day_ms.shape[0]

    c = agg["close"][:, j]
    hi, lo = agg["high"][:, j], agg["low"][:, j]
    rv, bpv, mx = agg["rv"][:, j], agg["bpv"][:, j], agg["maxabs"][:, j]
    qv, tr, ofi = agg["qv"][:, j], agg["trades"][:, j], agg["ofi"][:, j]

    with np.errstate(invalid="ignore", divide="ignore"):
        ret1 = c / lag(c) - 1.0
        raw: dict[str, np.ndarray] = {}

        # ---- family A: BTC's own time series --------------------------------------
        for h in (1, 2, 3, 5, 10, 21, 63):
            raw[f"RET_{h}"] = c / lag(c, h) - 1.0
        raw["RV_1"] = np.sqrt(np.maximum(rv, 0) * ANNUALIZE)
        raw["RV_5"] = np.sqrt(np.maximum(roll(rv, 5, np.mean), 0) * ANNUALIZE)
        raw["RV_21"] = np.sqrt(np.maximum(roll(rv, 21, np.mean), 0) * ANNUALIZE)
        raw["VOL_EXPAND"] = raw["RV_5"] / raw["RV_21"]
        raw["VOL_OF_VOL"] = roll(np.sqrt(np.maximum(rv, 0)), 21, lambda s: s.std(ddof=1)) / \
            np.where(roll(np.sqrt(np.maximum(rv, 0)), 21, np.mean) > 0,
                     roll(np.sqrt(np.maximum(rv, 0)), 21, np.mean), np.nan)
        raw["JUMP_FRAC_21"] = roll(np.maximum(rv - bpv, 0) / np.where(rv > 0, rv, np.nan),
                                   21, np.mean)
        raw["MAXABS_5"] = roll(mx, 5, np.mean)
        raw["RANGE_5"] = roll((hi - lo) / c, 5, np.mean)
        raw["RANGE_21"] = roll((hi - lo) / c, 21, np.mean)
        lo21, hi21 = roll(lo, 21, np.min), roll(hi, 21, np.max)
        raw["CLOSE_LOC_21"] = (c - lo21) / np.where(hi21 - lo21 > 0, hi21 - lo21, np.nan)
        raw["DD_FROM_HIGH_63"] = c / roll(c, 63, np.max) - 1.0
        raw["DIST_MA_21"] = c / roll(c, 21, np.mean) - 1.0
        raw["DIST_MA_63"] = c / roll(c, 63, np.mean) - 1.0
        raw["AC1_21"] = roll(ret1, 22, lambda s: float(np.corrcoef(s[:-1], s[1:])[0, 1])
                             if s.size > 3 and s[:-1].std() > 0 and s[1:].std() > 0 else np.nan)
        raw["SKEW_21"] = roll(ret1, 21, lambda s: float(((s - s.mean()) ** 3).mean()
                                                        / max(s.std() ** 3, 1e-12)))
        raw["OFI_1"] = ofi
        raw["OFI_5"] = roll(ofi, 5, np.mean)
        raw["OFI_21"] = roll(ofi, 21, np.mean)
        raw["OFI_TREND"] = raw["OFI_5"] - raw["OFI_21"]
        size = np.log(qv / tr)
        raw["TRADE_SIZE_Z"] = size - roll(size, 21, np.mean)
        raw["TRADE_COUNT_ACC"] = roll(tr, 5, np.mean) / roll(tr, 21, np.mean)
        raw["AMIHUD_21"] = np.log(roll(np.abs(ret1) / qv, 21, np.mean))

        # ---- family B: the information universe as sensors -------------------------
        others = [k for k in range(len(symbols)) if k != j]
        ac, aqv, aofi = agg["close"][:, others], agg["qv"][:, others], agg["ofi"][:, others]
        alive = agg["live"][:, others]
        aret1 = ac / np.roll(ac, 1, axis=0) - 1.0
        aret1[0] = np.nan
        aret5 = ac / np.roll(ac, 5, axis=0) - 1.0
        aret5[:5] = np.nan
        ma21 = np.full_like(ac, np.nan)
        for t in range(20, n):
            blk = ac[t - 20:t + 1]
            ma21[t] = np.nanmean(blk, axis=0)
        above = np.where(alive & np.isfinite(ac) & np.isfinite(ma21), ac > ma21, np.nan)
        raw["BREADTH_MA21"] = np.nanmean(above.astype(float), axis=1)
        raw["BREADTH_POS_5"] = np.nanmean(np.where(alive & np.isfinite(aret5),
                                                   (aret5 > 0).astype(float), np.nan), axis=1)
        raw["XS_DISP_5"] = roll(np.nanstd(np.where(alive, aret1, np.nan), axis=1), 5, np.mean)
        raw["XS_DISP_21"] = roll(np.nanstd(np.where(alive, aret1, np.nan), axis=1), 21, np.mean)

        # Mean pairwise correlation from INTRADAY returns: 21 days x 95 bars is 1995
        # observations per pair, against 21 with daily closes.
        with np.errstate(invalid="ignore", divide="ignore"):
            lr_all = np.log(panel["close"][:, :, 1:] / panel["close"][:, :, :-1])
        mean_corr = np.full(n, np.nan)
        for t in range(21, n):
            blk = lr_all[t - 20:t + 1]
            flat = blk.transpose(1, 0, 2).reshape(len(symbols), -1)
            good = np.isfinite(flat).mean(axis=1) > 0.9
            if good.sum() < 6:
                continue
            m = np.where(np.isfinite(flat[good]), flat[good], 0.0)
            cm = np.corrcoef(m)
            mean_corr[t] = float(np.nanmean(cm[np.triu_indices_from(cm, k=1)]))
        raw["MEAN_CORR_21"] = mean_corr

        btc5 = c / lag(c, 5) - 1.0
        rank = np.full(n, np.nan)
        for t in range(5, n):
            peers = aret5[t][alive[t] & np.isfinite(aret5[t])]
            if peers.size >= 6 and np.isfinite(btc5[t]):
                rank[t] = float((peers < btc5[t]).mean())
        raw["BTC_RANK_5"] = rank
        univ_qv = np.nansum(np.where(alive, aqv, np.nan), axis=1) + qv
        raw["BTC_VOL_SHARE"] = qv / np.where(univ_qv > 0, univ_qv, np.nan)
        alt_agg1 = np.nanmedian(np.where(alive, aret1, np.nan), axis=1)
        raw["ALT_LEAD_1"] = alt_agg1
        raw["ALT_LEAD_3"] = roll(alt_agg1, 3, np.mean)
        raw["ALT_MINUS_BTC_5"] = np.nanmedian(np.where(alive, aret5, np.nan), axis=1) - btc5
        raw["MKT_OFI_5"] = roll(np.nanmean(np.where(alive, aofi, np.nan), axis=1), 5, np.mean)
        raw["UNIVERSE_VOL_ACC"] = roll(univ_qv, 5, np.mean) / roll(univ_qv, 21, np.mean)
        if funding_panel is not None:
            raw["XS_FUNDING_MEAN_5"] = roll(np.nanmean(funding_panel, axis=1), 5, np.mean)
        else:
            raw["XS_FUNDING_MEAN_5"] = np.full(n, np.nan)

        # ---- family C: positioning and basis --------------------------------------
        met = load_metrics(symbol, day_ms)
        fund = load_funding(symbol, day_ms)
        basis = load_basis(symbol, day_ms)
        raw["FUNDING_1"] = fund
        raw["FUNDING_5"] = roll(fund, 5, np.mean)
        raw["FUNDING_21"] = roll(fund, 21, np.mean)
        raw["FUNDING_Z"] = (fund - roll(fund, 63, np.mean)) / \
            np.where(roll(fund, 63, lambda s: s.std(ddof=1)) > 0,
                     roll(fund, 63, lambda s: s.std(ddof=1)), np.nan)
        oi, oiv = met["oi"], met["oi_value"]
        raw["OI_CHG_1"] = oi / lag(oi) - 1.0
        raw["OI_CHG_5"] = oi / lag(oi, 5) - 1.0
        raw["OI_VALUE_Z"] = (np.log(oiv) - roll(np.log(oiv), 63, np.mean)) / \
            np.where(roll(np.log(oiv), 63, lambda s: s.std(ddof=1)) > 0,
                     roll(np.log(oiv), 63, lambda s: s.std(ddof=1)), np.nan)
        # Rising price on rising open interest is new money; rising price on FALLING
        # open interest is short covering, which exhausts. Sign product captures it.
        raw["OI_PRICE_DIVERGENCE_5"] = np.sign(c / lag(c, 5) - 1.0) * np.sign(oi / lag(oi, 5) - 1.0)
        raw["TOPTRADER_LS"] = met["tt_sum_ls"]
        raw["TOPTRADER_LS_Z"] = (met["tt_sum_ls"] - roll(met["tt_sum_ls"], 63, np.mean)) / \
            np.where(roll(met["tt_sum_ls"], 63, lambda s: s.std(ddof=1)) > 0,
                     roll(met["tt_sum_ls"], 63, lambda s: s.std(ddof=1)), np.nan)
        raw["TOPTRADER_MINUS_CROWD"] = met["tt_count_ls"] - met["crowd_count_ls"]
        raw["TAKER_LS_VOL_5"] = roll(met["taker_ls"], 5, np.mean)
        raw["BASIS_1"] = basis
        raw["BASIS_5"] = roll(basis, 5, np.mean)
        raw["BASIS_21"] = roll(basis, 21, np.mean)
        raw["BASIS_Z"] = (basis - roll(basis, 63, np.mean)) / \
            np.where(roll(basis, 63, lambda s: s.std(ddof=1)) > 0,
                     roll(basis, 63, lambda s: s.std(ddof=1)), np.nan)
        raw["BASIS_CHG_5"] = basis - lag(basis, 5)

    # ---- shift one day, then standardise causally --------------------------------
    X = np.full((n, len(FEATURES)), np.nan)
    availability = np.zeros((n, len(FEATURES)), dtype=bool)
    for k, name in enumerate(FEATURES):
        series = np.asarray(raw[name], dtype=np.float64)
        shifted = np.full(n, np.nan)
        shifted[1:] = series[:-1]          # row t uses data through the close of t-1
        availability[:, k] = np.isfinite(shifted)
        X[:, k] = causal_z(shifted)

    # "Not available yet" becomes the mean, which encodes no information rather than
    # an imputed value. The availability mask travels with the matrix.
    Xf = np.where(np.isfinite(X), X, 0.0)

    # ---- family D: the targets the mandate actually asked for ---------------------
    targets = {}
    for h in HORIZONS:
        fwd = np.full(n, np.nan)
        mfe = np.full(n, np.nan)
        mae = np.full(n, np.nan)
        fvol = np.full(n, np.nan)
        for t in range(1, n - h):
            base = c[t - 1]
            if not np.isfinite(base) or base <= 0:
                continue
            seg_hi, seg_lo = hi[t:t + h], lo[t:t + h]
            end = c[t + h - 1]
            if np.isfinite(end):
                fwd[t] = end / base - 1.0
            if np.isfinite(seg_hi).any():
                mfe[t] = np.nanmax(seg_hi) / base - 1.0
            if np.isfinite(seg_lo).any():
                mae[t] = np.nanmin(seg_lo) / base - 1.0
            seg_rv = rv[t:t + h]
            if np.isfinite(seg_rv).any():
                fvol[t] = float(np.sqrt(np.maximum(np.nansum(seg_rv), 0) * ANNUALIZE / h))
        targets[f"fwd_{h}"] = fwd
        targets[f"mfe_{h}"] = mfe
        targets[f"mae_{h}"] = mae
        targets[f"fvol_{h}"] = fvol

    return {"features": Xf, "availability": availability, "close": c, "high": hi, "low": lo,
            "rv": rv, "qv": qv, "funding": load_funding(symbol, day_ms),
            "basis": load_basis(symbol, day_ms), **{f"target_{k}": v for k, v in targets.items()}}


def main() -> None:
    z = np.load(INTRADAY, allow_pickle=True)
    panel = {k: z[k] for k in z.files}
    agg = daily_from_intraday(panel)
    print(f"information universe {panel['close'].shape[1]} symbols, "
          f"{panel['close'].shape[0]} days")

    # Cross-sectional funding proxy from the frozen cache: funding cash per unit over
    # price is a funding rate, and it exists for all forty names.
    import sys
    sys.path.insert(0, str(REPO / "tools"))
    import claude_l021_independent_replay as rep
    fr = rep.load_panel()
    with np.errstate(invalid="ignore", divide="ignore"):
        fpanel = ((fr["funding_before"] + fr["funding_during"].sum(axis=2) + fr["funding_after"])
                  / np.where(fr["close"] > 0, fr["close"], np.nan))

    out, report = {}, {}
    for symbol in EXECUTION_UNIVERSE:
        d = build(symbol, panel, agg, fpanel)
        for k, v in d.items():
            out[f"{symbol}__{k}"] = v
        cov = d["availability"].mean(axis=0)
        report[symbol] = {
            "feature_coverage": {n: round(float(c), 4) for n, c in zip(FEATURES, cov)},
            "by_family": {fam: round(float(np.mean([cov[i] for i, n in enumerate(FEATURES)
                                                    if FAMILY_OF[n] == fam])), 4)
                          for fam in sorted(set(FAMILY_OF.values()))},
            "target_coverage": {f"fwd_{h}": round(float(np.isfinite(d[f"target_fwd_{h}"]).mean()), 4)
                                for h in HORIZONS},
            "funding_days": int(np.isfinite(d["funding"]).sum()),
            "basis_days": int(np.isfinite(d["basis"]).sum()),
        }
        print(f"\n{symbol}: family coverage {report[symbol]['by_family']}")
        print(f"  funding {report[symbol]['funding_days']}d, basis {report[symbol]['basis_days']}d")

    out["day_ms"] = panel["day_ms"]
    out["feature_names"] = np.array(FEATURES)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, **out)
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    manifest = {
        "execution_universe": EXECUTION_UNIVERSE,
        "information_universe_size": int(panel["close"].shape[1]),
        "features_path": str(OUT.relative_to(REPO)),
        "features_sha256": digest,
        "n_features": len(FEATURES),
        "families": {fam: [n for n in FEATURES if FAMILY_OF[n] == fam]
                     for fam in sorted(set(FAMILY_OF.values()))},
        "horizons": HORIZONS,
        "targets": "forward return, realised volatility, and favourable/adverse excursion at "
                   "each horizon -- a distribution, not a direction",
        "causality": "row t uses data strictly through the 23:45 close of day t-1; the book "
                     "executes from 00:30 on day t",
        "standardisation": "each feature z-scored against its OWN expanding history, prior days "
                           "only, clipped at 4 sigma. Unavailable features become the mean after "
                           "standardisation and an availability mask travels with the matrix.",
        "per_symbol": report,
    }
    (OUT.parent / "btc_features.manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(REPO)} sha {digest[:16]}...")


if __name__ == "__main__":
    main()
