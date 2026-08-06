"""G002: does passive execution produce a net-positive economy, and is it signal or bounce?

Contract: artifacts/freezes/g002_passive_execution_contract.json.

The RANDOM control is the primary object. Posting a buy below the market and filling only
when price falls to it beats the open for ANY signal, including none, and that gain is the
bid-ask bounce. So every signal is read as an increment over random at the same parameters,
and random alone answers the larger question of whether liquidity provision pays here.

TRAIN and consumed: this can refute, it cannot promote.
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from greenfield.flow_state import (  # noqa: E402
    bar_move, flow_imbalance, load_panels, magnitude_bands, tercile_thresholds, trailing_sigma,
)
from greenfield.passive_fill import (  # noqa: E402
    DEFAULT_HALF_SPREAD_BP, aggregate, simulate_symbol,
)

CONTRACT = ROOT / "artifacts" / "freezes" / "g002_passive_execution_contract.json"
SPREADS = ROOT / "artifacts" / "results" / "m09_lineage_041_event_conditional_spread.json"
OUT = ROOT / "artifacts" / "results" / "g002_passive_execution.json"
PANELS = [ROOT / "data" / "derived" / "intraday" / "train_15m_panel.npz",
          ROOT / "data" / "derived" / "intraday" / "train_15m_thin_stratum.npz"]

K_LADDER = [0.25, 0.5, 1.0]
M_LADDER = [0.25, 0.5, 1.0]
PRIMARY_K, PRIMARY_M = 0.5, 0.5
FILL_WINDOW, HOLD_BARS = 1, 16
SEED = 20260806


def half_spreads(symbols: list) -> dict:
    if not SPREADS.exists():
        return {s: DEFAULT_HALF_SPREAD_BP for s in symbols}
    d = json.loads(SPREADS.read_text(encoding="utf-8")).get("per_symbol", {})
    return {s: float(d[s]["median_half_spread_bps"]) if s in d else DEFAULT_HALF_SPREAD_BP
            for s in symbols}


def build_sides(panel: dict) -> dict:
    """The three declared signals, as (T, N) arrays of +1 / -1 / 0."""
    ofi = flow_imbalance(panel["quote_volume"], panel["taker_buy_quote"])
    move = bar_move(panel["open"], panel["close"])
    sigma = trailing_sigma(move)
    with np.errstate(invalid="ignore", divide="ignore"):
        z = move / sigma
    hi_f, _ = magnitude_bands(ofi, tercile_thresholds(np.abs(ofi)))
    hi_m, _ = magnitude_bands(z, tercile_thresholds(np.abs(z)))

    vacuum = np.where(hi_f & hi_m, -np.sign(ofi), 0.0)          # against the aggressor
    disloc = np.where(hi_m, -np.sign(z), 0.0)                   # against the move

    # RANDOM is matched on where and when the signals fire: same bars, random side. That
    # keeps the comparison from being contaminated by the times the signals prefer.
    rng = np.random.default_rng(SEED)
    fires = (vacuum != 0) | (disloc != 0)
    coin = rng.integers(0, 2, size=vacuum.shape) * 2 - 1
    random_ = np.where(fires, coin, 0.0)
    return {"RANDOM": random_, "VACUUM_REVERSION": vacuum, "DISLOCATION_REVERSION": disloc,
            "_sigma": sigma}


def run(panel: dict, sides: dict, sigma: np.ndarray, hs: dict, k: float, m: float,
        fill_window: int, hold_bars: int, force_taker_exit: bool = False) -> dict:
    o, h, l, c = panel["open"], panel["high"], panel["low"], panel["close"]
    out = {}
    for name, side in sides.items():
        if name.startswith("_"):
            continue
        per_symbol = []
        for j, sym in enumerate(panel["symbols"]):
            per_symbol.append(simulate_symbol(
                o[:, j], h[:, j], l[:, j], c[:, j], sigma[:, j], side[:, j],
                k, m, fill_window, hold_bars, hs.get(sym, DEFAULT_HALF_SPREAD_BP),
                force_taker_exit))
        out[name] = aggregate(per_symbol, panel["day_index"])
    return out


def main() -> int:
    for p in PANELS:
        if not p.exists():
            print(f"missing panel {p}"); return 1
    print(f"contract {CONTRACT.name}")
    panel = load_panels(PANELS)
    T, N = panel["close"].shape
    print(f"panel    {N} symbols x {T} bars")
    sides = build_sides(panel)
    sigma = sides.pop("_sigma")
    hs = half_spreads(panel["symbols"])
    for name, s in sides.items():
        print(f"  signal {name:24s} fires {int((s != 0).sum()):>10,}")

    print(f"\n=== primary: k={PRIMARY_K} m={PRIMARY_M} fill_window={FILL_WINDOW} "
          f"hold={HOLD_BARS} bars ===")
    primary = run(panel, sides, sigma, hs, PRIMARY_K, PRIMARY_M, FILL_WINDOW, HOLD_BARS)
    base = primary["RANDOM"]["net_bp_per_signal"]
    print(f"{'signal':24s}{'signals':>11s}{'fill':>7s}{'net/filled':>12s}"
          f"{'net/signal':>12s}{'vs RANDOM':>11s}{'forced exit':>12s}")
    for name, r in primary.items():
        if not r.get("signals"):
            continue
        print(f"{name:24s}{r['signals']:>11,}{r['fill_rate']:>7.3f}"
              f"{r['net_bp_per_filled']:>12.2f}{r['net_bp_per_signal']:>12.3f}"
              f"{r['net_bp_per_signal'] - base:>+11.3f}{r['forced_taker_exit_share']:>12.3f}")

    print(f"\n=== the null across the (k, m) grid: net bp per signal for RANDOM ===")
    print(f"{'k \\ m':>8s}" + "".join(f"{m:>10.2f}" for m in M_LADDER))
    grid = {}
    for k in K_LADDER:
        row = []
        for m in M_LADDER:
            r = run(panel, {"RANDOM": sides["RANDOM"]}, sigma, hs, k, m,
                    FILL_WINDOW, HOLD_BARS)["RANDOM"]
            grid[f"k{k}_m{m}"] = r
            row.append(r["net_bp_per_signal"] if r.get("signals") else float("nan"))
        print(f"{k:>8.2f}" + "".join(f"{v:>10.3f}" for v in row))

    print("\n=== P5: every exit forced to a taker close (assume the limit never fills) ===")
    forced = run(panel, sides, sigma, hs, PRIMARY_K, PRIMARY_M, FILL_WINDOW, HOLD_BARS,
                 force_taker_exit=True)
    for name, r in forced.items():
        if r.get("signals"):
            print(f"  {name:24s} net/signal {r['net_bp_per_signal']:>+8.3f}")

    rnd = primary["RANDOM"]
    # A non-finite statistic is a broken run, not a pass. The first version of this logic
    # let NaN fall through to "proceed", because NaN <= base is False -- exactly the way a
    # verdict should never be reached.
    finite = [np.isfinite(r.get("net_bp_per_signal", np.nan))
              for r in primary.values() if r.get("signals")]
    if not finite or not all(finite):
        verdict = "VOID_NON_FINITE_STATISTIC"
    elif rnd["net_bp_per_signal"] <= 0:
        verdict = "C1_PASSIVE_CANNOT_RESCUE_A_WEAK_EDGE"
    elif all(primary[s]["net_bp_per_signal"] <= base for s in primary if s != "RANDOM"):
        verdict = "C2_ECONOMY_IS_LIQUIDITY_PROVISION_NOT_SIGNAL"
    else:
        verdict = "SIGNAL_BEATS_THE_BOUNCE_PROCEED"
    print(f"\nRANDOM net bp per signal {rnd['net_bp_per_signal']:+.3f}   "
          f"fill rate {rnd['fill_rate']:.3f}")
    print(f"VERDICT {verdict}")

    def clean(d: dict) -> dict:
        return {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")}
                for k, v in d.items() if isinstance(v, dict)}

    OUT.write_text(json.dumps({
        "id": "G002-PASSIVE-EXECUTION-ECONOMICS",
        "mission": "MISSION-12",
        "contract": str(CONTRACT.relative_to(ROOT)).replace("\\", "/"),
        "declared_before_first_number": True,
        "split": "TRAIN, consumed. Can refute, cannot promote.",
        "primary_parameters": {"k": PRIMARY_K, "m": PRIMARY_M,
                               "fill_window_bars": FILL_WINDOW, "hold_bars": HOLD_BARS},
        "primary": clean(primary),
        "random_grid": clean(grid),
        "p5_forced_taker_exit": clean(forced),
        "random_baseline_net_bp_per_signal": base,
        "verdict": verdict,
        "limitations": json.loads(CONTRACT.read_text(encoding="utf-8"))["declared_limitations"],
    }, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
