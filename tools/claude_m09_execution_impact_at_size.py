"""Measure the impact term of the round-trip cost instead of assuming it.

Contract: artifacts/freezes/m09_execution_impact_at_size_contract.json, committed before
the first number here was computed.

Every cascade-family verdict was measured against a 42bp round trip built as
``2 * (6.0 fee + 3 * 2.0 half_spread + 3 * 3.0 slippage)``. The tool that produced it
records the half-spread as *measured* -- 0.019bp on BTCUSDT, 4.279bp on the thinnest
name -- and records the slippage term as an explicitly declared fallback standing in for
one unmeasured quantity: the impact of a taker order walking a book. Roughly 30 of the
42bp is therefore a placeholder, and by D-047 cost is the dominant term in every verdict.

This walks real book depth. ``bookDepth`` gives cumulative USDT notional resting within
+/-1%..5% of mid, so for an order of Q USDT it answers directly how far into the book the
order reaches. Two interpolations are computed and both bound the truth from above,
because bookDepth cannot see inside the 1% band and real books are densest at the touch:

* ``uniform``  -- notional spread evenly in price across each band; VWAP of the fill.
* ``marginal`` -- the whole order charged at the deepest offset it reaches.

The decision statistic is ``marginal`` at the p99 of the stressed decile of snapshots,
where "stressed" means the top decile of absolute implied-mid move. Pessimistic on both
axes, declared in advance.

Nothing here reopens a verdict. LINEAGE-042, -045 and -046 stand as recorded; clause F3
stays closed by human gate. This changes a cost parameter for future contracts only.
"""

from __future__ import annotations

import json
import pathlib
import sys
import zipfile

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import binance_um_path  # noqa: E402

MANIFEST = ROOT / "data" / "microstructure" / "manifest.json"
SPREAD_RESULT = ROOT / "artifacts" / "results" / "m09_lineage_041_event_conditional_spread.json"
CONTRACT = ROOT / "artifacts" / "freezes" / "m09_execution_impact_at_size_contract.json"
OUT = ROOT / "artifacts" / "results" / "m09_execution_impact_at_size.json"

# --- declared in the contract, not tunable here -------------------------------------
SIZE_LADDER = [100, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000]
BANDS = 5                      # +/-1% .. +/-5%
BAND_WIDTH_BP = 100.0          # each band is 1% wide
FEE_BPS_PER_SIDE = 5.5         # feeTier 0 taker is 5.0bp; 5.5 is left conservative
HALF_SPREAD_FLOOR_BPS = 1.0    # the project's legacy assumption; a floor, never a cap
STRESS_DECILE = 0.90           # top decile of |implied-mid move| is the stressed set
DECISION_QUANTILE = 0.99       # p99 within the stressed set
EXCLUDED_FROM_FORWARD_BOOK = ("FTMUSDT", "TRBUSDT")
OPERATIVE_SIZE_CURRENT_ACCOUNT = 500
LEGACY_ROUND_TRIP_BPS = 42.0


def depth_dir() -> pathlib.Path:
    return binance_um_path("bookDepth", "daily", "vendor_zip")


def load_symbol(symbol: str) -> pd.DataFrame | None:
    """Read every daily bookDepth zip for one symbol into one timestamp-sorted frame."""
    root = depth_dir()
    files = sorted((root / symbol).glob("*.zip")) if (root / symbol).is_dir() \
        else sorted(root.glob(f"{symbol}-bookDepth-*.zip"))
    if not files:
        return None
    frames = []
    for f in files:
        with zipfile.ZipFile(f) as z:
            inner = z.namelist()[0]
            with z.open(inner) as fh:
                frames.append(pd.read_csv(fh))
    df = pd.concat(frames, ignore_index=True)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df.sort_values(["timestamp", "percentage"], ignore_index=True)


def pivot_book(df: pd.DataFrame) -> dict:
    """Reshape long rows into per-snapshot cumulative-notional matrices per side.

    Returns ask/bid cumulative notional of shape (T, 5) plus the implied mid. A snapshot
    missing any of the ten bands is dropped rather than patched: a half-read book would
    understate depth and so understate cost, and this measurement may only err expensive.
    """
    notional = df.pivot_table(index="timestamp", columns="percentage",
                              values="notional", aggfunc="last")
    depth = df.pivot_table(index="timestamp", columns="percentage",
                           values="depth", aggfunc="last")
    ask_cols = [b for b in range(1, BANDS + 1)]
    bid_cols = [-b for b in range(1, BANDS + 1)]
    need = ask_cols + bid_cols
    if any(c not in notional.columns for c in need):
        return {}
    complete = notional[need].notna().all(axis=1) & depth[need].notna().all(axis=1)
    notional, depth = notional[complete], depth[complete]
    if notional.empty:
        return {}

    ask = notional[ask_cols].to_numpy(dtype=np.float64)
    bid = notional[bid_cols].to_numpy(dtype=np.float64)
    # notional/depth is the average price of the liquidity resting in a band. Band 1 on
    # each side brackets mid, so their mean is a mid estimate good to about the band width.
    ask_px = notional[1].to_numpy(np.float64) / np.maximum(depth[1].to_numpy(np.float64), 1e-12)
    bid_px = notional[-1].to_numpy(np.float64) / np.maximum(depth[-1].to_numpy(np.float64), 1e-12)
    mid = 0.5 * (ask_px + bid_px)
    return {
        "ask": ask, "bid": bid, "mid": mid,
        "timestamps": notional.index.to_numpy(),
        "snapshots_total": int(len(complete)),
        "snapshots_complete": int(complete.sum()),
    }


def incremental(cum: np.ndarray) -> np.ndarray:
    """Per-band notional from the cumulative series, guarding non-monotone rows."""
    inc = np.diff(cum, axis=1, prepend=np.zeros((cum.shape[0], 1)))
    return np.maximum(inc, 0.0)


def walk_book(inc: np.ndarray, notional_usdt: float) -> dict:
    """Impact in bp of taking ``notional_usdt`` through the book, per snapshot.

    ``uniform`` is the VWAP under liquidity spread evenly in price inside each band.
    ``marginal`` charges the whole order at the deepest offset reached. Orders that cannot
    fill within 5% of mid are flagged rather than assigned a number.
    """
    n = inc.shape[0]
    remaining = np.full(n, float(notional_usdt))
    cost = np.zeros(n)
    deepest = np.zeros(n)
    for b in range(BANDS):
        band = inc[:, b]
        take = np.clip(np.minimum(remaining, band), 0.0, None)
        frac = np.where(band > 0, take / np.maximum(band, 1e-30), 0.0)
        lo = b * BAND_WIDTH_BP
        cost += take * (lo + frac * BAND_WIDTH_BP / 2.0)
        deepest = np.where(take > 0, lo + frac * BAND_WIDTH_BP, deepest)
        remaining -= take
    infeasible = remaining > 1e-6
    return {
        "uniform": np.where(infeasible, np.nan, cost / notional_usdt),
        "marginal": np.where(infeasible, np.nan, deepest),
        "infeasible": infeasible,
    }


def measure_symbol(symbol: str) -> dict | None:
    df = load_symbol(symbol)
    if df is None or df.empty:
        return None
    book = pivot_book(df)
    if not book:
        return None

    ask_inc, bid_inc = incremental(book["ask"]), incremental(book["bid"])
    mid = book["mid"]

    # Stressed set: the top decile of absolute move against the previous snapshot. This is
    # the honest proxy for "the book while price is dislocating", which is exactly the
    # state the 3 x 3.0bp slippage fallback was standing in for.
    with np.errstate(invalid="ignore", divide="ignore"):
        move = np.abs(np.diff(mid, prepend=mid[:1]) / np.maximum(mid, 1e-12))
    finite_move = move[np.isfinite(move)]
    stress_cut = float(np.quantile(finite_move, STRESS_DECILE)) if finite_move.size else np.nan
    stressed = np.isfinite(move) & (move >= stress_cut)

    per_size = {}
    for q in SIZE_LADDER:
        a, b = walk_book(ask_inc, q), walk_book(bid_inc, q)
        row = {"infeasible_fraction": float(np.mean(a["infeasible"] | b["infeasible"]))}
        for regime in ("uniform", "marginal"):
            rt = a[regime] + b[regime]          # entry crosses one side, exit the other
            ok = np.isfinite(rt)
            st = ok & stressed
            row[regime] = {
                "round_trip_median_bp": float(np.nanmedian(rt[ok])) if ok.any() else None,
                "round_trip_p99_all_bp": float(np.nanquantile(rt[ok], 0.99)) if ok.any() else None,
                "round_trip_p99_stressed_bp":
                    float(np.nanquantile(rt[st], DECISION_QUANTILE)) if st.any() else None,
                "n": int(ok.sum()), "n_stressed": int(st.sum()),
            }
        per_size[str(q)] = row

    # R4: does depth actually thin out under stress? Reported either way.
    band1_all = np.nanmedian(ask_inc[:, 0] + bid_inc[:, 0])
    band1_stressed = np.nanmedian((ask_inc[:, 0] + bid_inc[:, 0])[stressed]) if stressed.any() else np.nan
    return {
        "snapshots": book["snapshots_complete"],
        "snapshots_dropped_incomplete": book["snapshots_total"] - book["snapshots_complete"],
        "days": int(pd.Series(book["timestamps"]).dt.date.nunique()),
        "band1_notional_usdt_median_both_sides": float(band1_all),
        "band1_notional_usdt_median_stressed": float(band1_stressed),
        "depth_ratio_stressed_over_all": float(band1_stressed / band1_all) if band1_all > 0 else None,
        "stress_cut_abs_move": stress_cut,
        "cumulative_monotone": bool((np.diff(book["ask"], axis=1) >= -1e-6).all()
                                    and (np.diff(book["bid"], axis=1) >= -1e-6).all()),
        "per_size": per_size,
    }


def measured_half_spreads() -> dict:
    if not SPREAD_RESULT.exists():
        return {}
    d = json.loads(SPREAD_RESULT.read_text(encoding="utf-8"))
    return {k: float(v["median_half_spread_bps"]) for k, v in d.get("per_symbol", {}).items()}


def main() -> int:
    root = depth_dir()
    if not root.is_dir():
        print("bookDepth directory absent -- VOID by rule R6")
        return 1
    symbols = sorted(p.name for p in root.iterdir() if p.is_dir()) or \
        sorted({p.name.split("-")[0] for p in root.glob("*.zip")})
    print(f"contract   {CONTRACT.name}")
    print(f"symbols    {len(symbols)}: {', '.join(symbols)}")
    print("fee 5.5bp/side (feeTier 0 taker is 5.0), half-spread measured and floored at "
          "1.0bp/side, impact MEASURED here\n")

    half = measured_half_spreads()
    results, void = {}, []
    for s in symbols:
        m = measure_symbol(s)
        if m is None or m["snapshots"] < 100:
            void.append(s)
            continue
        if not m["cumulative_monotone"]:
            print(f"  {s:10s} VOID -- cumulative notional not monotone across bands")
            void.append(s)
            continue
        results[s] = m
        hs = half.get(s)
        hs_used = max(hs, HALF_SPREAD_FLOOR_BPS) if hs is not None else HALF_SPREAD_FLOOR_BPS
        m["half_spread_bps_measured"] = hs
        m["half_spread_bps_used"] = hs_used
        m["fixed_terms_round_trip_bp"] = 2 * FEE_BPS_PER_SIDE + 2 * hs_used
        for q, row in m["per_size"].items():
            imp = row["marginal"]["round_trip_p99_stressed_bp"]
            row["revised_round_trip_bp"] = (
                None if imp is None else m["fixed_terms_round_trip_bp"] + imp)
        print(f"  {s:10s} {m['snapshots']:6d} snapshots over {m['days']:2d} days   "
              f"1% band ${m['band1_notional_usdt_median_both_sides']:>14,.0f}   "
              f"stressed/all depth {m['depth_ratio_stressed_over_all']:.3f}   "
              f"half-spread {hs_used:.3f}bp")

    if not results:
        print("\nno symbol produced a usable measurement -- VOID by R6, 42bp stands")
        return 1

    print(f"\n=== revised round trip (bp), decision statistic: marginal, p99 of stressed "
          f"decile ===\n{'symbol':11s}" + "".join(f"{q:>9,}" for q in SIZE_LADDER))
    for s, m in results.items():
        cells = []
        for q in SIZE_LADDER:
            v = m["per_size"][str(q)]["revised_round_trip_bp"]
            inf = m["per_size"][str(q)]["infeasible_fraction"]
            cells.append("  INFEAS" if inf > 0.5 else (f"{v:9.1f}" if v is not None else "        -"))
        print(f"{s:11s}" + "".join(cells))

    def worst(size: int, exclude: tuple = ()) -> float | None:
        vals = [m["per_size"][str(size)]["revised_round_trip_bp"] for s, m in results.items()
                if s not in exclude and m["per_size"][str(size)]["revised_round_trip_bp"] is not None]
        return max(vals) if vals else None

    universe = {}
    for q in SIZE_LADDER:
        universe[str(q)] = {
            "worst_of_all_measured_bp": worst(q),
            "worst_of_forward_tradeable_bp": worst(q, EXCLUDED_FROM_FORWARD_BOOK),
        }

    op = universe[str(OPERATIVE_SIZE_CURRENT_ACCOUNT)]
    decision = op["worst_of_forward_tradeable_bp"]
    verdict = "R1_FLOOR_STANDS_OR_RISES" if (decision is None or decision >= LEGACY_ROUND_TRIP_BPS) \
        else "R2_REVISED_FOR_FUTURE_CONTRACTS_ONLY"

    print(f"\n=== universe-level, at the operative size "
          f"${OPERATIVE_SIZE_CURRENT_ACCOUNT:,} (Demo $4,996.30 at 10% risk, 1x) ===")
    print(f"  worst of all 12 measured        {op['worst_of_all_measured_bp']:.1f} bp")
    print(f"  worst of forward-tradeable 10   {decision:.1f} bp   "
          f"(excludes {', '.join(EXCLUDED_FROM_FORWARD_BOOK)})")
    print(f"  legacy constant                 {LEGACY_ROUND_TRIP_BPS:.1f} bp")
    print(f"\nVERDICT {verdict}")

    payload = {
        "id": "M09-EXECUTION-IMPACT-AT-SIZE",
        "contract": str(CONTRACT.relative_to(ROOT)).replace("\\", "/"),
        "declared_before_first_number": True,
        "source": {
            "dataset": "${TRADING_DATA_ROOT}/Downloaded/Binance/futures_um/bookDepth/daily/vendor_zip",
            "venue": "Binance USD-M futures public daily archive",
            "window": "2023-06-01..2023-06-14",
            "split": "DEVELOPMENT, not sealed",
            "access": "public, read-only, unauthenticated, already on disk; no network in "
                      "this run, no credentials, no account, no orders, no mainnet",
            "checksums": json.loads(MANIFEST.read_text(encoding="utf-8")).get("checksum_verified")
            if MANIFEST.exists() else None,
        },
        "method": {
            "decision_statistic": "marginal interpolation, p99 within the top decile of "
                                  "absolute implied-mid move",
            "why_conservative": "bookDepth cannot see inside the 1% band and real books are "
                                "densest at the touch, so spreading liquidity uniformly out "
                                "to 1% overstates a small order's cost. Both regimes bound "
                                "the truth from above.",
            "fee_bps_per_side": FEE_BPS_PER_SIDE,
            "half_spread_floor_bps_per_side": HALF_SPREAD_FLOOR_BPS,
            "round_trip": "entry crosses one side, exit the other, so impact is summed "
                          "across the ask and bid books at the same size",
        },
        "size_ladder_usdt": SIZE_LADDER,
        "per_symbol": results,
        "universe_level": universe,
        "operative_size_usdt": OPERATIVE_SIZE_CURRENT_ACCOUNT,
        "legacy_round_trip_bps": LEGACY_ROUND_TRIP_BPS,
        "verdict": verdict,
        "void_symbols": void,
        "binding_constraints": [
            "no consumed verdict is recomputed: LINEAGE-042, -045 and -046 stand as recorded",
            "clause F3 remains closed by human gate; nothing here bears on it",
            "the number carried forward is the pessimistic one, never the median",
        ],
        "declared_limitations": json.loads(CONTRACT.read_text(encoding="utf-8"))["declared_limitations"],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(f"\nwrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
