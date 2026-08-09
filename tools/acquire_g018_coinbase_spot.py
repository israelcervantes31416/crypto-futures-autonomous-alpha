"""Acquire the frozen G018 Coinbase daily DEVELOPMENT candles, without authentication."""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import coinbase_spot_candles_path  # noqa: E402

MANIFEST = ROOT / "artifacts" / "results" / "g018_coinbase_acquisition_manifest.json"
HOST = "api.exchange.coinbase.com"
START = datetime(2021, 12, 1, tzinfo=timezone.utc)
STOP = datetime(2024, 1, 1, tzinfo=timezone.utc)
PRODUCTS = ("BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "DOGE", "LINK", "AVAX", "LTC")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _request(product: str, start: datetime, stop: datetime) -> list[list[float]]:
    query = urllib.parse.urlencode({
        "granularity": 86400,
        "start": start.isoformat().replace("+00:00", "Z"),
        "end": stop.isoformat().replace("+00:00", "Z"),
    })
    url = f"https://{HOST}/products/{product}-USD/candles?{query}"
    parsed = urllib.parse.urlparse(url)
    if parsed.hostname != HOST:
        raise RuntimeError("exact Coinbase host guard failed")
    request = urllib.request.Request(url, headers={"User-Agent": "crypto-futures-autonomous-alpha-g018/1"})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, list):
        raise ValueError("unexpected Coinbase candle payload")
    return payload


def main() -> int:
    output = coinbase_spot_candles_path("1d")
    output.mkdir(parents=True, exist_ok=True)
    manifest = {
        "contract": "artifacts/freezes/g018_cross_venue_spot_leadership_contract.json",
        "host": HOST, "window": {"first": START.isoformat(), "last_exclusive": STOP.isoformat()},
        "products_fixed": list(PRODUCTS), "selection_opened": False, "objects": {},
        "access": "public read-only unauthenticated; no account, credentials or orders",
    }
    tasks = []
    for product in PRODUCTS:
        cursor = START
        while cursor < STOP:
            chunk_stop = min(cursor + timedelta(days=250), STOP)
            tasks.append((product, cursor, chunk_stop))
            cursor = chunk_stop
    grouped = {product: {"rows": {}, "requests": 0, "error": None} for product in PRODUCTS}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(_request, product, start, stop): (product, start, stop)
                   for product, start, stop in tasks}
        for future in as_completed(futures):
            product, _, _ = futures[future]
            try:
                payload = future.result()
            except urllib.error.HTTPError as exc:
                if exc.code in (400, 404):
                    grouped[product]["error"] = f"HTTP_{exc.code}_PRODUCT_UNAVAILABLE"
                    continue
                raise
            grouped[product]["requests"] += 1
            for row in payload:
                if not isinstance(row, list) or len(row) < 6:
                    continue
                timestamp = int(row[0])
                if int(START.timestamp()) <= timestamp < int(STOP.timestamp()):
                    grouped[product]["rows"][timestamp] = row

    for product in PRODUCTS:
        rows = grouped[product]["rows"]
        requests = grouped[product]["requests"]
        error = grouped[product]["error"]
        if error:
            manifest["objects"][product] = {"status": error, "requests": requests, "rows": 0}
            continue
        ordered = [rows[key] for key in sorted(rows)]
        path = output / f"{product}USD.npz"
        if ordered:
            values = np.asarray(ordered, float)
            np.savez_compressed(path, day_ms=(values[:, 0] * 1000).astype(np.int64),
                                low=values[:, 1], high=values[:, 2], open=values[:, 3],
                                close=values[:, 4], volume_base=values[:, 5])
            manifest["objects"][product] = {
                "status": "ACQUIRED", "requests": requests, "rows": len(ordered),
                "first_day_ms": int(values[0, 0] * 1000), "last_day_ms": int(values[-1, 0] * 1000),
                "path": str(path.relative_to(ROOT)), "sha256": _sha256(path),
            }
        else:
            manifest["objects"][product] = {"status": "EMPTY", "requests": requests, "rows": 0}
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
