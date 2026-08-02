"""Acquire bounded Bybit public spot and linear daily klines for DEVELOPMENT."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


BASE_URL = "https://api.bybit.com"
ENDPOINT = "/v5/market/kline"
SOURCE_DOC = "https://bybit-exchange.github.io/docs/v5/market/kline"
MAX_PAGE = 1000
REQUEST_DELAY_SECONDS = 0.10
ALLOWED_CATEGORIES = {"spot", "linear", "inverse"}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _request(params: dict[str, str | int]) -> dict[str, object]:
    url = f"{BASE_URL}{ENDPOINT}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "crypto-futures-autonomous-alpha/lineage-005"},
    )
    last_error: Exception | None = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if payload.get("retCode") != 0:
                raise RuntimeError(
                    f"Bybit error {payload.get('retCode')}: {payload.get('retMsg')}"
                )
            return payload
        except (OSError, urllib.error.URLError, json.JSONDecodeError) as exc:
            last_error = exc
            time.sleep(0.5 * (2**attempt))
    raise RuntimeError("Bybit public kline request failed after retries") from last_error


def fetch_symbol(
    category: str, symbol: str, start_ms: int, end_ms_exclusive: int
) -> dict[str, np.ndarray]:
    if category not in ALLOWED_CATEGORIES:
        raise ValueError(f"unsupported category: {category}")
    cursor = end_ms_exclusive - 1
    rows: dict[int, tuple[float, float, float, float, float, float]] = {}
    while cursor >= start_ms:
        payload = _request(
            {
                "category": category,
                "symbol": symbol,
                "interval": "D",
                "end": cursor,
                "limit": MAX_PAGE,
            }
        )
        result = payload["result"]
        if result.get("category") != category or result.get("symbol") != symbol:
            raise RuntimeError(f"unexpected Bybit kline identity for {category} {symbol}")
        batch = result.get("list", [])
        if not batch:
            break
        timestamps = [int(row[0]) for row in batch]
        for row, timestamp in zip(batch, timestamps):
            if start_ms <= timestamp < end_ms_exclusive:
                values = tuple(float(value) for value in row[1:7])
                if not np.all(np.isfinite(values)) or min(values[:4]) <= 0:
                    raise ValueError(f"invalid kline for {category} {symbol}")
                previous = rows.setdefault(timestamp, values)
                if previous != values:
                    raise ValueError(f"conflicting duplicate kline for {category} {symbol}")
        oldest = min(timestamps)
        if oldest <= start_ms:
            break
        if oldest > cursor:
            raise RuntimeError(f"non-monotonic kline pagination for {category} {symbol}")
        cursor = oldest - 1
        time.sleep(REQUEST_DELAY_SECONDS)
    ordered = sorted(rows)
    if not ordered:
        raise ValueError(f"no klines for {category} {symbol}")
    timestamps = np.asarray(ordered, dtype=np.int64)
    if np.any(np.diff(timestamps) <= 0):
        raise ValueError(f"duplicate or unordered klines for {category} {symbol}")
    matrix = np.asarray([rows[value] for value in ordered], dtype=np.float64)
    return {
        "open_time_ms": timestamps,
        "open": matrix[:, 0],
        "high": matrix[:, 1],
        "low": matrix[:, 2],
        "close": matrix[:, 3],
        "volume": matrix[:, 4],
        "turnover": matrix[:, 5],
    }


def acquire(
    *,
    output_root: Path,
    symbols: list[str],
    start_ms: int,
    end_ms_exclusive: int,
    categories: tuple[str, ...] = ("linear", "spot"),
) -> dict[str, object]:
    if not categories or any(value not in ALLOWED_CATEGORIES for value in categories):
        raise ValueError(f"unsupported kline categories: {categories}")
    if output_root.exists():
        raise FileExistsError(f"output root already exists: {output_root}")
    output_root.parent.mkdir(parents=True, exist_ok=True)
    partial = output_root.parent / f"{output_root.name}.partial-{uuid.uuid4().hex}"
    partial.mkdir()
    artifacts: list[dict[str, object]] = []
    for category in categories:
        for symbol in symbols:
            arrays = fetch_symbol(category, symbol, start_ms, end_ms_exclusive)
            path = partial / f"DEVELOPMENT_{category}_{symbol}_D.npz"
            np.savez_compressed(
                path,
                category=np.asarray(category),
                symbol=np.asarray(symbol),
                interval=np.asarray("D"),
                **arrays,
            )
            artifacts.append(
                {
                    "category": category,
                    "symbol": symbol,
                    "interval": "D",
                    "relative_path": path.name,
                    "sha256": _sha256(path),
                    "bytes": path.stat().st_size,
                    "rows": int(arrays["open_time_ms"].size),
                    "first_timestamp_ms": int(arrays["open_time_ms"][0]),
                    "last_timestamp_ms": int(arrays["open_time_ms"][-1]),
                }
            )
    manifest: dict[str, object] = {
        "schema_version": "1.0",
        "dataset_id": "bybit_public_daily_klines",
        "phase": "DEVELOPMENT_OPEN",
        "source": "BYBIT_V5_PUBLIC_MARKET_API",
        "base_url": BASE_URL,
        "endpoint": ENDPOINT,
        "source_documentation": SOURCE_DOC,
        "credentials_used": False,
        "order_endpoints_used": False,
        "requested_period_ms": [start_ms, end_ms_exclusive],
        "symbols": symbols,
        "categories": list(categories),
        "interval": "D",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "artifacts": artifacts,
        "sealed_holdout_acquired": False,
        "b10_validation_policy": "CONSUMED_PROHIBITED_NOT_READ",
        "b10_test_confirmation": "SEALED_UNOPENED",
    }
    manifest_path = partial / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    partial.rename(output_root)
    manifest["manifest_sha256"] = _sha256(output_root / "manifest.json")
    return manifest


def _date_ms(value: str) -> int:
    return int(np.datetime64(value, "ms").astype(np.int64))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--symbol", action="append", required=True)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end-exclusive", required=True)
    parser.add_argument(
        "--category",
        action="append",
        choices=tuple(sorted(ALLOWED_CATEGORIES)),
        help="repeat to override the default linear+spot acquisition",
    )
    args = parser.parse_args()
    result = acquire(
        output_root=args.output_root,
        symbols=sorted(set(args.symbol)),
        start_ms=_date_ms(args.start),
        end_ms_exclusive=_date_ms(args.end_exclusive),
        categories=tuple(args.category) if args.category else ("linear", "spot"),
    )
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
