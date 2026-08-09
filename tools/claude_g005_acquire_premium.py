"""Acquire premium-index history for the core symbols. Public, read-only, unauthenticated.

premiumIndex is the perp-versus-index gap that funding is computed from, so it carries the
basis at a finer resolution than the funding payment itself and is not a transform of price.
Monthly archive files, one per symbol-month, so the request count stays bounded.

No credentials, no account, no orders, no mainnet trading surface.
"""

from __future__ import annotations

import io
import pathlib
import sys
import time
import urllib.request
import zipfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import binance_um_path  # noqa: E402

CORE = ROOT / "data" / "derived" / "intraday" / "train_15m_panel.npz"
BASE = "https://data.binance.vision/data/futures/um/monthly/premiumIndexKlines"
MONTHS = [f"{y}-{m:02d}" for y in range(2020, 2026) for m in range(1, 13)]


def store_root() -> pathlib.Path:
    return binance_um_path("premiumIndexKlines", "1h", "normalized_numpy")


def main() -> int:
    store = store_root()
    store.mkdir(parents=True, exist_ok=True)
    syms = [str(s) for s in np.load(CORE, allow_pickle=True)["symbols"]]
    got = 0
    for s in syms:
        out = store / f"{s}.npy"
        if out.exists():
            continue
        rows = []
        for mo in MONTHS:
            url = f"{BASE}/{s}/1d/{s}-1d-{mo}.zip"
            try:
                with urllib.request.urlopen(url, timeout=30) as r:
                    z = zipfile.ZipFile(io.BytesIO(r.read()))
                    with z.open(z.namelist()[0]) as fh:
                        for line in fh.read().decode().splitlines():
                            p = line.split(",")
                            if p and p[0].isdigit():
                                rows.append((float(p[0]), float(p[1]), float(p[4])))
            except Exception:                                  # noqa: BLE001
                continue                                       # month absent for this symbol
            time.sleep(0.05)
        if rows:
            np.save(out, np.array(sorted(set(rows)), dtype=np.float64))
            got += 1
            print(f"  {s:12s} {len(rows):>6,} daily premium rows")
    print(f"acquired premium for {got} symbols into {store}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
