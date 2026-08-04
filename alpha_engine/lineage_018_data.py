"""Atomic public Bybit hourly acquisition for Lineage-018."""

from __future__ import annotations

import argparse
import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from alpha_engine.bybit_kline_data import _request, _sha256


HOUR_MS = 3_600_000
START_MS = int(np.datetime64("2021-12-01T00:00:00", "ms").astype(np.int64))
END_MS = int(np.datetime64("2025-12-08T00:00:00", "ms").astype(np.int64))
CONTRACT_SHA256 = "bcb9e6639452771b279e53bea54ec4db41c2e774135620a3021b7be93b70f020"
SYMBOLS = (
    "ADAUSDT", "BCHUSDT", "BNBUSDT", "BTCUSDT", "DOGEUSDT",
    "ETHUSDT", "LINKUSDT", "LTCUSDT", "SOLUSDT", "XRPUSDT",
)
MAX_PAGE = 1000


def fetch_symbol(symbol: str) -> tuple[dict[str, np.ndarray], int]:
    if symbol not in SYMBOLS:
        raise ValueError("symbol outside frozen allowlist")
    cursor = END_MS - 1
    rows: dict[int, tuple[float, float, float, float, float, float]] = {}
    requests = 0
    while cursor >= START_MS:
        payload = _request({
            "category": "linear", "symbol": symbol, "interval": "60",
            "end": cursor, "limit": MAX_PAGE,
        })
        requests += 1
        result = payload["result"]
        if result.get("category") != "linear" or result.get("symbol") != symbol:
            raise RuntimeError(f"unexpected Bybit identity: {symbol}")
        batch = result.get("list", [])
        if not batch:
            break
        timestamps = [int(row[0]) for row in batch]
        for row, timestamp in zip(batch, timestamps):
            if START_MS <= timestamp < END_MS:
                if timestamp % HOUR_MS:
                    raise ValueError(f"non-hourly timestamp: {symbol}")
                values = tuple(float(value) for value in row[1:7])
                if not np.all(np.isfinite(values)) or min(values[:4]) <= 0 or min(values[4:]) < 0:
                    raise ValueError(f"invalid hourly kline: {symbol}")
                previous = rows.setdefault(timestamp, values)
                if previous != values:
                    raise ValueError(f"conflicting hourly duplicate: {symbol}")
        oldest = min(timestamps)
        if oldest <= START_MS:
            break
        if oldest > cursor:
            raise RuntimeError(f"non-monotonic hourly pagination: {symbol}")
        cursor = oldest - 1
        time.sleep(0.10)
    ordered = sorted(rows)
    if not ordered:
        raise ValueError(f"no hourly klines: {symbol}")
    timestamps = np.asarray(ordered, dtype=np.int64)
    if np.any(np.diff(timestamps) <= 0) or timestamps[0] != START_MS or timestamps[-1] != END_MS - HOUR_MS:
        raise ValueError(f"hourly boundary incomplete: {symbol}")
    matrix = np.asarray([rows[value] for value in ordered], dtype=np.float64)
    return {
        "open_time_ms": timestamps, "open": matrix[:, 0], "high": matrix[:, 1],
        "low": matrix[:, 2], "close": matrix[:, 3], "volume": matrix[:, 4],
        "turnover": matrix[:, 5],
    }, requests


def _download(symbol: str) -> tuple[str, dict[str, np.ndarray], int]:
    arrays, requests = fetch_symbol(symbol)
    return symbol, arrays, requests


def acquire(output_root: Path) -> dict[str, object]:
    if output_root.exists():
        raise FileExistsError(f"output exists: {output_root}")
    output_root.parent.mkdir(parents=True, exist_ok=True)
    partial = output_root.parent / f"{output_root.name}.partial-{uuid.uuid4().hex}"
    partial.mkdir()
    artifacts: list[dict[str, object]] = []
    request_count = 0
    with ThreadPoolExecutor(max_workers=2) as executor:
        for symbol, arrays, requests in executor.map(_download, SYMBOLS):
            path = partial / f"DEVELOPMENT_linear_{symbol}_1h.npz"
            np.savez_compressed(
                path, category=np.asarray("linear"), symbol=np.asarray(symbol),
                interval=np.asarray("60"), **arrays,
            )
            request_count += requests
            artifacts.append({
                "symbol": symbol, "category": "linear", "interval": "60",
                "relative_path": path.name, "sha256": _sha256(path),
                "bytes": path.stat().st_size, "rows": int(arrays["open_time_ms"].size),
                "first_timestamp_ms": int(arrays["open_time_ms"][0]),
                "last_timestamp_ms": int(arrays["open_time_ms"][-1]),
                "requests": requests,
            })
    manifest = {
        "schema_version": "1.0", "dataset_id": "m03_lineage_018_bybit_linear_1h_development",
        "phase": "DEVELOPMENT_OPEN", "contract_sha256": CONTRACT_SHA256,
        "source": "BYBIT_V5_PUBLIC_MARKET_API", "endpoint": "/v5/market/kline",
        "source_documentation": "https://bybit-exchange.github.io/docs/v5/market/kline",
        "requested_period_ms": [START_MS, END_MS], "symbols": list(SYMBOLS),
        "category": "linear", "interval": "60", "request_count": request_count,
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "credentials_used": False, "order_endpoints_used": False,
        "binance_2026_acquired": False, "test_confirmation_opened": False,
        "artifacts": artifacts,
    }
    path = partial / "manifest.json"
    path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    partial.rename(output_root)
    return {
        "output_root": str(output_root), "manifest_sha256": _sha256(output_root / "manifest.json"),
        "artifacts": len(artifacts), "requests": request_count,
        "binance_2026_acquired": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(acquire(args.output_root), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
