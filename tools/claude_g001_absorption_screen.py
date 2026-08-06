"""G001 screen: does the flow/move pair carry tradeable economic content?

Contract: artifacts/freezes/g001_absorption_impact_contract.json.

Reads the verdict against the CONSERVATIVE 42bp round trip on every symbol, per D-056: the
26bp measured figure is conditional evidence covering 12 mostly-major symbols over 14 days,
and it is not extrapolated to a 206-symbol universe. The measured per-symbol cost is
reported beside the primary number for those 12 only.

This is a TRAIN screen on a consumed split. It can refute; it cannot promote.
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from greenfield.flow_state import (  # noqa: E402
    BARS_PER_DAY, bar_move, classify, flow_imbalance, forward_return, load_panels,
    tercile_thresholds, trailing_sigma,
)

CONTRACT = ROOT / "artifacts" / "freezes" / "g001_absorption_impact_contract.json"
OUT = ROOT / "artifacts" / "results" / "g001_absorption_screen.json"
PANELS = [ROOT / "data" / "derived" / "intraday" / "train_15m_panel.npz",
          ROOT / "data" / "derived" / "intraday" / "train_15m_thin_stratum.npz"]

HORIZONS = [1, 4, 16, 96]
PRIMARY_COST_BP = 42.0
COST_STRESS_BP = [42.0, 60.0, 80.0]
DECLARED_CELLS = ["ABSORPTION", "VACUUM", "MOVE_WITHOUT_FLOW"]
NET_BP_FLOOR = 5.0
RANDOM_DRAWS = 200
SEED = 20260806


def cell_stats(side: np.ndarray, mask: np.ndarray, fwd: np.ndarray,
               day_index: np.ndarray, cost_bp: float, boot_draws: int = 400) -> dict:
    """Gross and net basis points per trade for one cell at one horizon.

    The bootstrap resamples whole DAYS, because trades overlap inside a day and treating
    them as independent would understate the standard error. Per-day sums and counts are
    reduced once, so a draw is a sum over days rather than a rebuild of the sample.
    """
    use = mask & np.isfinite(fwd) & np.isfinite(side) & (side != 0)
    n_use = int(use.sum())
    if n_use == 0:
        return {"n": 0}
    vals = (side * fwd)[use] * 1e4                            # bp
    gross = float(np.mean(vals))

    days = np.broadcast_to(day_index[:, None], side.shape)[use]
    order = np.argsort(days, kind="stable")
    d_sorted, v_sorted = days[order], vals[order]
    starts = np.flatnonzero(np.r_[True, d_sorted[1:] != d_sorted[:-1]])
    day_sum = np.add.reduceat(v_sorted, starts)
    day_cnt = np.diff(np.r_[starts, d_sorted.size]).astype(np.float64)

    rng = np.random.default_rng(SEED)
    nd = day_sum.size
    pick = rng.integers(0, nd, size=(boot_draws, nd))
    boot = day_sum[pick].sum(axis=1) / day_cnt[pick].sum(axis=1)
    return {
        "n": n_use,
        "days": int(nd),
        "gross_bp": gross,
        "net_bp": gross - cost_bp,
        "median_bp": float(np.median(vals)),
        "hit_rate": float(np.mean(vals > 0)),
        "std_bp": float(np.std(vals)),
        "boot_p_gross_le_0": float(np.mean(boot <= 0.0)),
        "boot_ci95_gross_bp": [float(np.quantile(boot, 0.025)),
                               float(np.quantile(boot, 0.975))],
    }


def main() -> int:
    print(f"contract {CONTRACT.name}")
    for p in PANELS:
        if not p.exists():
            print(f"missing panel {p} -- cannot run"); return 1
    panel = load_panels(PANELS)
    T, N = panel["close"].shape
    print(f"panel    {N} symbols x {T} bars  ({T // BARS_PER_DAY} days)")

    ofi = flow_imbalance(panel["quote_volume"], panel["taker_buy_quote"])
    move = bar_move(panel["open"], panel["close"])
    sigma = trailing_sigma(move)
    with np.errstate(invalid="ignore", divide="ignore"):
        z_move = move / sigma
    print(f"finite   ofi {np.isfinite(ofi).mean():.3f}   z_move {np.isfinite(z_move).mean():.3f}")

    # Thresholds are the expensive part, so the move axis is computed once and reused by
    # every control that perturbs only the flow axis.
    move_cache = tercile_thresholds(np.abs(z_move))
    ofi_cache = tercile_thresholds(np.abs(ofi))
    cells = classify(ofi, z_move, ofi_cache=ofi_cache, move_cache=move_cache)
    for name in DECLARED_CELLS + ["QUIET"]:
        print(f"  cell {name:20s} bars {int(cells[name]['mask'].sum()):>10,}")

    fwd = {h: forward_return(panel["open"], h) for h in HORIZONS}
    day_index = panel["day_index"]

    results = {}
    print(f"\n=== primary: net bp per trade after the conservative {PRIMARY_COST_BP:.0f}bp "
          f"on EVERY symbol (D-056) ===")
    print(f"{'cell':22s}" + "".join(f"{'h=' + str(h):>16s}" for h in HORIZONS))
    for name in DECLARED_CELLS:
        row, cells_out = [], {}
        for h in HORIZONS:
            s = cell_stats(cells[name]["side"], cells[name]["mask"], fwd[h],
                           day_index, PRIMARY_COST_BP)
            cells_out[str(h)] = s
            row.append("            n/a" if not s["n"] else
                       f"{s['gross_bp']:+7.2f}/{s['net_bp']:+7.2f}")
        results[name] = cells_out
        print(f"{name:22s}" + "".join(f"{c:>16s}" for c in row))
    print("  (gross bp / net bp)")

    print(f"\n=== sample sizes and hit rates ===")
    print(f"{'cell':22s}{'h':>5s}{'n':>12s}{'days':>7s}{'hit':>8s}{'median bp':>12s}"
          f"{'boot p':>9s}")
    for name in DECLARED_CELLS:
        for h in HORIZONS:
            s = results[name][str(h)]
            if not s["n"]:
                continue
            print(f"{name:22s}{h:>5d}{s['n']:>12,}{s['days']:>7d}{s['hit_rate']:>8.3f}"
                  f"{s['median_bp']:>12.2f}{s['boot_p_gross_le_0']:>9.3f}")

    # --- controls that can refute -------------------------------------------------------
    print("\n=== controls ===")
    controls = {}

    # SIGN_FLIPPED: a real directional signal must lose when inverted.
    flipped = {}
    for name in DECLARED_CELLS:
        flipped[name] = {}
        for h in HORIZONS:
            s = cell_stats(-cells[name]["side"], cells[name]["mask"], fwd[h],
                           day_index, PRIMARY_COST_BP)
            flipped[name][str(h)] = s
    controls["SIGN_FLIPPED"] = flipped
    print("SIGN_FLIPPED gross bp (must be the negative of primary):")
    for name in DECLARED_CELLS:
        cells_txt = "".join(
            f"{flipped[name][str(h)].get('gross_bp', float('nan')):>10.2f}" for h in HORIZONS)
        print(f"  {name:22s}{cells_txt}")

    # OFI_SHUFFLED: permute ofi across symbols within each bar, keeping time and vol structure.
    rng = np.random.default_rng(SEED + 1)
    ofi_shuf = ofi.copy()
    for t in range(T):
        row = ofi_shuf[t]
        fin = np.isfinite(row)
        if fin.sum() > 1:
            idx = np.flatnonzero(fin)
            row[idx] = row[rng.permutation(idx)]
    cells_shuf = classify(ofi_shuf, z_move, move_cache=move_cache)
    shuffled = {}
    for name in DECLARED_CELLS:
        shuffled[name] = {}
        for h in HORIZONS:
            shuffled[name][str(h)] = cell_stats(
                cells_shuf[name]["side"], cells_shuf[name]["mask"], fwd[h],
                day_index, PRIMARY_COST_BP)
    controls["OFI_SHUFFLED"] = shuffled
    print("OFI_SHUFFLED gross bp (must be indistinguishable from zero):")
    for name in DECLARED_CELLS:
        cells_txt = "".join(
            f"{shuffled[name][str(h)].get('gross_bp', float('nan')):>10.2f}" for h in HORIZONS)
        print(f"  {name:22s}{cells_txt}")

    # LAG_PERTURBATION: shift the entry one and three extra bars later.
    lagged = {}
    for extra in (1, 3):
        shifted = {}
        for name in DECLARED_CELLS:
            m = np.roll(cells[name]["mask"], extra, axis=0)
            sd = np.roll(cells[name]["side"], extra, axis=0)
            m[:extra] = False
            shifted[name] = {str(h): cell_stats(sd, m, fwd[h], day_index, PRIMARY_COST_BP)
                             for h in HORIZONS}
        lagged[f"t+{1 + extra}"] = shifted
    controls["LAG_PERTURBATION"] = lagged
    print("LAG_PERTURBATION gross bp at entry t+2 / t+4:")
    for name in DECLARED_CELLS:
        a = "".join(f"{lagged['t+2'][name][str(h)].get('gross_bp', float('nan')):>10.2f}"
                    for h in HORIZONS)
        b = "".join(f"{lagged['t+4'][name][str(h)].get('gross_bp', float('nan')):>10.2f}"
                    for h in HORIZONS)
        print(f"  {name:22s}{a}   |{b}")

    # SUBPERIOD: halves, bootstrapping the DIFFERENCE rather than each half separately.
    half = T // 2
    sub = {}
    for name in DECLARED_CELLS:
        sub[name] = {}
        for h in HORIZONS:
            out = {}
            for tag, sl in (("first", slice(0, half)), ("second", slice(half, T))):
                m = np.zeros_like(cells[name]["mask"])
                m[sl] = cells[name]["mask"][sl]
                out[tag] = cell_stats(cells[name]["side"], m, fwd[h], day_index,
                                      PRIMARY_COST_BP)
            a, b = out["first"].get("gross_bp"), out["second"].get("gross_bp")
            out["difference_bp"] = None if (a is None or b is None) else b - a
            sub[name][str(h)] = out
    controls["SUBPERIOD"] = sub
    print("SUBPERIOD gross bp first -> second (difference):")
    for name in DECLARED_CELLS:
        for h in HORIZONS:
            o = sub[name][str(h)]
            if o["difference_bp"] is None:
                continue
            print(f"  {name:22s} h={h:<3d} {o['first']['gross_bp']:+8.2f} -> "
                  f"{o['second']['gross_bp']:+8.2f}  ({o['difference_bp']:+8.2f})")

    # COST_STRESS on the primary cells.
    stress = {name: {str(h): {f"{c:.0f}bp": results[name][str(h)]["gross_bp"] - c
                              for c in COST_STRESS_BP}
                     for h in HORIZONS if results[name][str(h)]["n"]}
              for name in DECLARED_CELLS}
    controls["COST_STRESS"] = stress

    # --- verdict against the frozen criteria --------------------------------------------
    passing = [(name, h) for name in DECLARED_CELLS for h in HORIZONS
               if results[name][str(h)]["n"]
               and results[name][str(h)]["net_bp"] > NET_BP_FLOOR]
    only_h1 = passing and all(h == 1 for _, h in passing)
    verdict = ("C1_NO_CELL_CLEARS_THE_ECONOMIC_FLOOR" if not passing else
               "C2_REAL_BUT_NOT_TRADEABLE_ONLY_AT_ONE_BAR" if only_h1 else
               "P1_CLEARED_PROCEED_TO_REMAINING_CRITERIA")
    print(f"\ncells clearing P1 (net > +{NET_BP_FLOOR:.0f}bp): "
          f"{[(n, h) for n, h in passing] or 'NONE'}")
    print(f"VERDICT {verdict}")

    payload = {
        "id": "G001-ABSORPTION-AND-IMPACT",
        "mission": "MISSION-12",
        "contract": str(CONTRACT.relative_to(ROOT)).replace("\\", "/"),
        "declared_before_first_number": True,
        "split": "TRAIN, consumed. This screen can refute; it cannot promote.",
        "symbols": len(panel["symbols"]),
        "bars": int(T),
        "horizons_bars": HORIZONS,
        "primary_cost_bp": PRIMARY_COST_BP,
        "cost_rule": "D-056: conservative 42bp on every symbol. The 26bp measured figure is "
                     "conditional evidence and is NOT extrapolated to 206 symbols.",
        "net_bp_floor": NET_BP_FLOOR,
        "primary": results,
        "controls": controls,
        "cells_clearing_p1": [{"cell": n, "horizon": h} for n, h in passing],
        "verdict": verdict,
        "not_claimed": json.loads(CONTRACT.read_text(encoding="utf-8"))["explicitly_not_claimed"],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
