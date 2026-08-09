"""Acquire the frozen G023 Coinbase 5m DEVELOPMENT candles without authentication."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import hashlib
import json
import sys
from pathlib import Path
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import coinbase_spot_candles_path  # noqa: E402

MANIFEST = ROOT / "artifacts" / "results" / "g023_coinbase_5m_acquisition_manifest.json"
HOST = "api.exchange.coinbase.com"
START = datetime(2023, 6, 25, tzinfo=timezone.utc)
STOP = datetime(2024, 1, 1, tzinfo=timezone.utc)
PRODUCTS = ("BTC-USD", "ETH-USD", "SOL-USD", "ADA-USD", "DOGE-USD", "LINK-USD", "AVAX-USD", "LTC-USD")
GRANULARITY_SECONDS = 300
CHUNK_CANDLES = 250
_SYSTEM_GETADDRINFO = socket.getaddrinfo


def _coinbase_ipv4_getaddrinfo(host: str, port: int, *args, **kwargs):
    """Avoid an unreachable local IPv6 route without weakening the HTTPS host guard."""
    answers = _SYSTEM_GETADDRINFO(host, port, *args, **kwargs)
    if host != HOST:
        return answers
    ipv4 = [answer for answer in answers if answer[0] == socket.AF_INET]
    if not ipv4:
        raise OSError("Coinbase host has no reachable IPv4 resolution")
    return ipv4


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _guard_request(product: str, start: datetime, stop: datetime) -> None:
    if product not in PRODUCTS:
        raise ValueError("product is outside frozen G023 allowlist")
    if start.tzinfo is None or stop.tzinfo is None:
        raise ValueError("G023 request timestamps must be timezone-aware")
    if start < START or stop > STOP or start >= stop:
        raise ValueError("request is outside frozen DEVELOPMENT window")
    if (stop - start).total_seconds() > GRANULARITY_SECONDS * CHUNK_CANDLES:
        raise ValueError("request exceeds frozen chunk size")


def _request(product: str, start: datetime, stop: datetime) -> list[list[float]]:
    _guard_request(product, start, stop)
    query = urllib.parse.urlencode({
        "granularity": GRANULARITY_SECONDS,
        "start": start.isoformat().replace("+00:00", "Z"),
        "end": stop.isoformat().replace("+00:00", "Z"),
    })
    url = f"https://{HOST}/products/{product}/candles?{query}"
    parsed = urllib.parse.urlparse(url)
    if parsed.hostname != HOST or parsed.scheme != "https":
        raise RuntimeError("exact Coinbase HTTPS host guard failed")
    request = urllib.request.Request(url, headers={"User-Agent": "crypto-futures-autonomous-alpha-g023/1"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if not isinstance(payload, list):
                raise ValueError("unexpected Coinbase candle payload")
            return payload
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 5:
                raise
            time.sleep(0.5 * (2**attempt))
        except urllib.error.URLError:
            if attempt == 5:
                raise
            time.sleep(0.5 * (2**attempt))
    raise RuntimeError("unreachable retry state")


def _tasks() -> list[tuple[str, datetime, datetime]]:
    tasks = []
    width = timedelta(seconds=GRANULARITY_SECONDS * CHUNK_CANDLES)
    for product in PRODUCTS:
        cursor = START
        while cursor < STOP:
            chunk_stop = min(cursor + width, STOP)
            tasks.append((product, cursor, chunk_stop))
            cursor = chunk_stop
    return tasks


def main() -> int:
    socket.getaddrinfo = _coinbase_ipv4_getaddrinfo
    output = coinbase_spot_candles_path("5m")
    output.mkdir(parents=True, exist_ok=True)
    grouped = {product: {"rows": {}, "requests": 0, "errors": []} for product in PRODUCTS}
    tasks = _tasks()
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(_request, product, start, stop): (product, start, stop)
                   for product, start, stop in tasks}
        for future in as_completed(futures):
            product, start, stop = futures[future]
            try:
                payload = future.result()
            except urllib.error.HTTPError as exc:
                grouped[product]["errors"].append({
                    "start": start.isoformat(), "stop": stop.isoformat(), "error": f"HTTP_{exc.code}",
                })
                continue
            grouped[product]["requests"] += 1
            for row in payload:
                if not isinstance(row, list) or len(row) < 6:
                    continue
                timestamp = int(row[0])
                if int(start.timestamp()) <= timestamp < int(stop.timestamp()) and timestamp % GRANULARITY_SECONDS == 0:
                    grouped[product]["rows"][timestamp] = [float(value) for value in row[:6]]

    expected = int((STOP - START).total_seconds() // GRANULARITY_SECONDS)
    manifest = {
        "contract": "artifacts/freezes/g023_intraday_cash_perp_dislocation_contract.json",
        "host": HOST,
        "window": {"first": START.isoformat(), "last_exclusive": STOP.isoformat()},
        "granularity_seconds": GRANULARITY_SECONDS,
        "chunk_candles": CHUNK_CANDLES,
        "products_fixed": list(PRODUCTS),
        "selection_opened": False,
        "access": "public read-only unauthenticated; no account, credentials or orders",
        "objects": {},
    }
    for product in PRODUCTS:
        rows = grouped[product]["rows"]
        ordered = np.asarray([rows[key] for key in sorted(rows)], float) if rows else np.empty((0, 6), float)
        path = output / f"{product.replace('-', '')}_5m.npz"
        if len(ordered):
            np.savez_compressed(
                path,
                bar_ms=(ordered[:, 0] * 1000).astype(np.int64),
                low=ordered[:, 1], high=ordered[:, 2], open=ordered[:, 3],
                close=ordered[:, 4], volume_base=ordered[:, 5],
            )
        manifest["objects"][product] = {
            "status": "ACQUIRED" if len(ordered) else "EMPTY",
            "requests_succeeded": grouped[product]["requests"],
            "requests_failed": len(grouped[product]["errors"]),
            "errors": grouped[product]["errors"],
            "rows": len(ordered),
            "expected_rows": expected,
            "coverage_fraction": len(ordered) / expected,
            "first_bar_ms": int(ordered[0, 0] * 1000) if len(ordered) else None,
            "last_bar_ms": int(ordered[-1, 0] * 1000) if len(ordered) else None,
            "path": str(path.relative_to(ROOT)) if len(ordered) else None,
            "sha256": _sha256(path) if len(ordered) else None,
        }
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "tasks": len(tasks),
        "products": {
            product: {
                "rows": value["rows"], "coverage_fraction": value["coverage_fraction"],
                "requests_failed": value["requests_failed"],
            }
            for product, value in manifest["objects"].items()
        },
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
