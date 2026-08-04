"""Extend the intraday panel from 40 to 80 liquid symbols, to test the Lineage-035 mechanism.

Lineage-035 found that going from four legs per side to eight raised risk-honest return
22% at LOWER drawdown, and that ten legs fails only because the frozen panel averages 18.17
live symbols -- a mechanical limit, not an economic one. If the mechanism is diversification
then a larger LIQUID universe should extend the effect; if it is something specific to those
twenty names it will not.

That is a real economic question with a prior pointing favourably: the earlier breadth test
on a 396-symbol panel found Sharpe rising to N about 60 and collapsing beyond, but it used a
proxy engine with no overlay, no netting and a flat cost. This extension lands in the range
that test identified as the peak, and it will be measured through the FULL engine at the
risk-honest gross.

The forty added symbols are the most liquid USDT perpetuals with at least 900 live days in
2020-2024 that are not already in the frozen panel. The history requirement automatically
excludes the TRADIFI_PERPETUAL instruments, which were onboarded from 2025-12 and have no
TRAIN data at all.

Dates: 2020-01-01..2024-12-31 exactly, TRAIN, already spent. Forbidden windows are refused
in code by the module this reuses. Public, read-only, checksum verified.
"""

from __future__ import annotations

import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import claude_intraday_panel_acquire as base  # noqa: E402

CANDIDATES = REPO / "artifacts" / "results" / "m03_universe_extension_candidates.json"
DEST = REPO / "data" / "derived" / "intraday"
OUT_PANEL = DEST / "train_15m_panel_extended.npz"
N_EXTRA = 40
MIN_LIVE_DAYS = 900


def extension_symbols() -> list[str]:
    payload = json.loads(CANDIDATES.read_text(encoding="utf-8"))
    picked = [c["symbol"] for c in payload["candidates"]
              if c["live_days"] >= MIN_LIVE_DAYS][:N_EXTRA]
    if len(picked) < N_EXTRA:
        raise SystemExit(f"only {len(picked)} candidates met the history requirement")
    return picked


def main() -> None:
    extra = extension_symbols()
    full = list(base.PANEL_UNIVERSE) + extra
    print(f"extending {len(base.PANEL_UNIVERSE)} -> {len(full)} symbols; "
          f"adding {len(extra)}: {', '.join(extra[:8])}...", flush=True)

    jobs = [(s, m) for m in base.months(base.TRAIN_START, base.TRAIN_END) for s in extra]
    tally: dict[str, int] = {}
    rows = 0
    with ThreadPoolExecutor(max_workers=10) as pool:
        for i, (_, _, status, r) in enumerate(pool.map(lambda a: base.one(*a), jobs), 1):
            tally[status] = tally.get(status, 0) + 1
            rows += r
            if i % 300 == 0:
                print(f"  {i}/{len(jobs)} objects, {rows:,} bars, {tally}", flush=True)
    print(json.dumps(tally), flush=True)

    # Reuse the base builder by temporarily widening its universe, so the extended panel is
    # assembled by exactly the same code that built the frozen one.
    original = base.PANEL_UNIVERSE
    base.PANEL_UNIVERSE = full
    try:
        panel = base.build_panel()
    finally:
        base.PANEL_UNIVERSE = original

    np.savez_compressed(OUT_PANEL, **{k: v for k, v in panel.items() if k != "coverage"})
    digest = hashlib.sha256(OUT_PANEL.read_bytes()).hexdigest()
    finite = np.isfinite(panel["close"])
    live_per_day = finite.any(axis=2).sum(axis=1)
    manifest = {
        "purpose": "test whether the Lineage-035 leg-diversification effect extends with a "
                   "larger LIQUID universe, through the full engine at risk-honest gross",
        "panel_path": str(OUT_PANEL.relative_to(REPO)),
        "panel_sha256": digest,
        "shape": list(panel["close"].shape),
        "frozen_symbols": len(original), "added_symbols": len(extra),
        "added": extra,
        "acquisition_by_status": tally,
        "bar_coverage_fraction": float(finite.mean()),
        "mean_symbols_with_bars_per_day": float(live_per_day.mean()),
        "median_symbols_with_bars_per_day": float(np.median(live_per_day)),
        "min_live_days_required": MIN_LIVE_DAYS,
        "window": f"{base.TRAIN_START}..{base.TRAIN_END}",
        "tradifi_excluded_automatically": "TRADIFI_PERPETUAL instruments were onboarded from "
                                         "2025-12 and therefore have zero TRAIN history, so the "
                                         "900-day requirement excludes them without a name filter",
    }
    (DEST / "train_15m_panel_extended.manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True, default=float), encoding="utf-8")
    print(json.dumps({k: v for k, v in manifest.items() if k != "added"}, indent=2, default=float))


if __name__ == "__main__":
    main()
