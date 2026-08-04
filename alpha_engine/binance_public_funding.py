"""Acquire fixed-scope public Binance COIN-M funding history.

Only the unauthenticated market-data GET declared in the companion DEVELOPMENT
spec is reachable from this module. Normalized data and request-page hashes are
written atomically outside Git.
"""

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
from typing import Callable

import numpy as np


BASE_URL = "https://dapi.binance.com"
ENDPOINT = "/dapi/v1/fundingRate"
SYMBOLS = ("BTCUSD_PERP", "ETHUSD_PERP", "XRPUSD_PERP")
START_MS = 1_609_459_200_000
END_MS_EXCLUSIVE = 1_735_689_600_000
LIMIT = 1000
MAX_GAP_MS = 8 * 60 * 60 * 1000
TIMESTAMP_JITTER_MS = 1000


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _fetch(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "crypto-futures-autonomous-alpha/public-history"},
        method="GET",
    )
    last_error: Exception | None = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except (OSError, urllib.error.URLError) as exc:
            last_error = exc
            time.sleep(0.5 * (2**attempt))
    raise RuntimeError(f"public funding request failed: {url}") from last_error


def _parse_page(
    raw: bytes, symbol: str, start_ms: int, end_ms_exclusive: int
) -> list[tuple[int, float, float]]:
    try:
        payload = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid Binance funding JSON") from exc
    if not isinstance(payload, list):
        raise ValueError("unexpected Binance funding payload")
    parsed: list[tuple[int, float, float]] = []
    for row in payload:
        if not isinstance(row, dict) or row.get("symbol") != symbol:
            raise ValueError(f"Binance funding symbol/schema drift: {symbol}")
        try:
            timestamp = int(row["fundingTime"])
            rate = float(row["fundingRate"])
            mark_text = row.get("markPrice", "")
            mark = float(mark_text) if mark_text not in (None, "") else np.nan
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Binance funding row drift: {symbol}") from exc
        if not start_ms <= timestamp < end_ms_exclusive:
            raise ValueError(f"Binance funding timestamp outside scope: {symbol}")
        if not np.isfinite(rate) or (np.isfinite(mark) and mark <= 0.0):
            raise ValueError(f"invalid Binance funding value: {symbol}")
        parsed.append((timestamp, rate, mark))
    if any(parsed[index][0] >= parsed[index + 1][0] for index in range(len(parsed) - 1)):
        raise ValueError(f"unordered Binance funding page: {symbol}")
    return parsed


def fetch_symbol(
    symbol: str,
    *,
    start_ms: int = START_MS,
    end_ms_exclusive: int = END_MS_EXCLUSIVE,
    transport: Callable[[str], bytes] = _fetch,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[dict[str, object]]]:
    if symbol not in SYMBOLS:
        raise ValueError(f"symbol outside fixed funding scope: {symbol}")
    if start_ms >= end_ms_exclusive:
        raise ValueError("invalid funding interval")
    cursor = start_ms
    rows: dict[int, tuple[float, float]] = {}
    pages: list[dict[str, object]] = []
    while cursor < end_ms_exclusive:
        query = urllib.parse.urlencode(
            {
                "symbol": symbol,
                "startTime": cursor,
                "endTime": end_ms_exclusive - 1,
                "limit": LIMIT,
            }
        )
        url = f"{BASE_URL}{ENDPOINT}?{query}"
        raw = transport(url)
        page = _parse_page(raw, symbol, cursor, end_ms_exclusive)
        pages.append(
            {
                "request_start_ms": cursor,
                "request_end_ms_exclusive": end_ms_exclusive,
                "rows": len(page),
                "response_sha256": _sha256_bytes(raw),
            }
        )
        if not page:
            break
        for timestamp, rate, mark in page:
            previous = rows.setdefault(timestamp, (rate, mark))
            if previous != (rate, mark):
                raise ValueError(f"conflicting Binance funding duplicate: {symbol}")
        next_cursor = page[-1][0] + 1
        if next_cursor <= cursor:
            raise ValueError(f"non-progressing Binance funding pagination: {symbol}")
        cursor = next_cursor

    timestamps = np.asarray(sorted(rows), dtype=np.int64)
    if timestamps.size < 2:
        raise ValueError(f"insufficient Binance funding history: {symbol}")
    gaps = np.diff(timestamps)
    if np.any(gaps <= 0) or int(np.max(gaps)) > MAX_GAP_MS + TIMESTAMP_JITTER_MS:
        raise ValueError(f"incomplete Binance funding history: {symbol}")
    if int(timestamps[0]) - start_ms > MAX_GAP_MS + TIMESTAMP_JITTER_MS:
        raise ValueError(f"late Binance funding history start: {symbol}")
    if end_ms_exclusive - int(timestamps[-1]) > MAX_GAP_MS + TIMESTAMP_JITTER_MS:
        raise ValueError(f"early Binance funding history end: {symbol}")
    rates = np.asarray([rows[int(value)][0] for value in timestamps], dtype=np.float64)
    marks = np.asarray([rows[int(value)][1] for value in timestamps], dtype=np.float64)
    return timestamps, rates, marks, pages


def acquire(output_root: Path) -> dict[str, object]:
    if output_root.exists():
        raise FileExistsError(f"public funding output root exists: {output_root}")
    output_root.parent.mkdir(parents=True, exist_ok=True)
    partial = output_root.parent / f"{output_root.name}.partial-{uuid.uuid4().hex}"
    partial.mkdir()
    artifacts: list[dict[str, object]] = []
    request_pages: list[dict[str, object]] = []
    try:
        for symbol in SYMBOLS:
            timestamps, rates, marks, pages = fetch_symbol(symbol)
            path = partial / f"DEVELOPMENT_{symbol}_funding.npz"
            np.savez_compressed(
                path,
                symbol=np.asarray(symbol),
                timestamp_ms=timestamps,
                funding_rate=rates,
                mark_price=marks,
            )
            artifacts.append(
                {
                    "symbol": symbol,
                    "relative_path": path.name,
                    "sha256": _sha256(path),
                    "bytes": path.stat().st_size,
                    "events": int(timestamps.size),
                    "first_timestamp_ms": int(timestamps[0]),
                    "last_timestamp_ms": int(timestamps[-1]),
                    "maximum_gap_ms": int(np.max(np.diff(timestamps))),
                }
            )
            request_pages.extend({"symbol": symbol, **page} for page in pages)
        manifest: dict[str, object] = {
            "schema_version": "1.0",
            "dataset_id": "m03_lineage_006_binance_cm_public_funding_development_2021_2024",
            "phase": "DEVELOPMENT_OPEN",
            "source": "BINANCE_PUBLIC_MARKET_DATA_GET",
            "base_url": BASE_URL,
            "endpoint": ENDPOINT,
            "source_documentation": "https://developers.binance.com/en/docs/llms.txt",
            "requested_period_ms": [START_MS, END_MS_EXCLUSIVE],
            "symbols": list(SYMBOLS),
            "credentials_used": False,
            "account_endpoints_used": False,
            "order_endpoints_used": False,
            "mainnet_execution_used": False,
            "sealed_holdout_acquired": False,
            "b10_validation_policy": "CONSUMED_PROHIBITED_NOT_READ",
            "b10_test_confirmation": "SEALED_UNOPENED",
            "retrieved_utc": datetime.now(timezone.utc).isoformat(),
            "request_pages": request_pages,
            "artifacts": artifacts,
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
    except Exception:
        # Keep partial evidence for diagnosis; it is uniquely named and never
        # treated as authoritative by a manifest router.
        raise


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(acquire(args.output_root), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
