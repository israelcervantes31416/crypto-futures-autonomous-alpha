"""Checksummed DEVELOPMENT acquisition for Lineage-013."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import time
import urllib.error
import urllib.request
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


BASE_URL = "https://data.binance.vision/data"
FUTURES = ("BTCUSDT", "BTCUSDC", "ETHUSDT", "ETHUSDC")
FX_SYMBOL = "USDCUSDT"
START_MONTH = "2024-01"
END_MONTH_EXCLUSIVE = "2026-01"
BOUNDARY_MS = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
CONTRACT_SHA256 = "5b2052f7f35e1d9805e552084fad6df130bf9faec8aa6d9c151291cbd83d6a63"


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def months() -> list[str]:
    return [
        str(value) for value in np.arange(
            np.datetime64(START_MONTH, "M"), np.datetime64(END_MONTH_EXCLUSIVE, "M"),
            dtype="datetime64[M]",
        )
    ]


def archive_url(kind: str, symbol: str, month: str) -> str:
    if month not in months():
        raise ValueError("month outside frozen DEVELOPMENT boundary")
    if kind == "funding" and symbol in FUTURES:
        name = f"{symbol}-fundingRate-{month}.zip"
        return f"{BASE_URL}/futures/um/monthly/fundingRate/{symbol}/{name}"
    if kind == "future_kline" and symbol in FUTURES:
        name = f"{symbol}-1h-{month}.zip"
        return f"{BASE_URL}/futures/um/monthly/klines/{symbol}/1h/{name}"
    if kind == "fx_kline" and symbol == FX_SYMBOL:
        name = f"{symbol}-1h-{month}.zip"
        return f"{BASE_URL}/spot/monthly/klines/{symbol}/1h/{name}"
    raise ValueError("archive outside frozen allowlist")


def fetch(url: str) -> bytes:
    request = urllib.request.Request(
        url, headers={"User-Agent": "crypto-futures-autonomous-alpha/lineage-013"}
    )
    last_error: Exception | None = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                return response.read()
        except (OSError, urllib.error.URLError) as exc:
            last_error = exc
            time.sleep(0.5 * 2**attempt)
    raise RuntimeError(f"public data request failed: {url}") from last_error


def parse_checksum(raw: bytes) -> str:
    fields = raw.decode("ascii").strip().split()
    if not fields or len(fields[0]) != 64 or any(char not in "0123456789abcdefABCDEF" for char in fields[0]):
        raise ValueError("invalid checksum sidecar")
    return fields[0].lower()


def _zip_rows(raw: bytes, identity: str) -> list[list[str]]:
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = [name for name in archive.namelist() if not name.endswith("/")]
        if len(names) != 1:
            raise ValueError(f"unexpected ZIP members: {identity}")
        return list(csv.reader(io.TextIOWrapper(archive.open(names[0]), encoding="utf-8")))


def parse_kline(raw: bytes, identity: str) -> dict[str, np.ndarray]:
    parsed: list[tuple[int, float, float, float, float, float, float]] = []
    for row in _zip_rows(raw, identity):
        if row and row[0].lower() in {"open_time", "open time"}:
            continue
        if len(row) < 12:
            raise ValueError(f"kline schema drift: {identity}")
        timestamp = int(row[0])
        if timestamp >= 10**15:
            if timestamp % 1000:
                raise ValueError(f"non-integral microsecond timestamp: {identity}")
            timestamp //= 1000
        if timestamp >= BOUNDARY_MS:
            raise ValueError(f"sealed kline: {identity}")
        values = tuple(float(row[index]) for index in (1, 2, 3, 4, 5, 7))
        if not np.all(np.isfinite(values)) or min(values[:4]) <= 0 or min(values[4:]) < 0:
            raise ValueError(f"invalid kline: {identity}")
        parsed.append((timestamp, *values))
    if not parsed:
        raise ValueError(f"empty kline: {identity}")
    matrix = np.asarray(sorted(parsed), dtype=np.float64)
    timestamps = matrix[:, 0].astype(np.int64)
    if np.any(np.diff(timestamps) <= 0):
        raise ValueError(f"duplicate kline: {identity}")
    return {
        "open_time_ms": timestamps, "open": matrix[:, 1], "high": matrix[:, 2],
        "low": matrix[:, 3], "close": matrix[:, 4], "volume": matrix[:, 5],
        "quote_volume": matrix[:, 6],
    }


def parse_funding(raw: bytes, identity: str) -> dict[str, np.ndarray]:
    rows = _zip_rows(raw, identity)
    if not rows or rows[0][:3] != ["calc_time", "funding_interval_hours", "last_funding_rate"]:
        raise ValueError(f"funding schema drift: {identity}")
    parsed: list[tuple[int, int, float]] = []
    for row in rows[1:]:
        if len(row) < 3:
            raise ValueError(f"funding row drift: {identity}")
        timestamp, interval, rate = int(row[0]), int(row[1]), float(row[2])
        if timestamp >= BOUNDARY_MS or timestamp >= 10**15 or interval <= 0 or not np.isfinite(rate):
            raise ValueError(f"invalid or sealed funding: {identity}")
        parsed.append((timestamp, interval, rate))
    if not parsed:
        raise ValueError(f"empty funding: {identity}")
    matrix = np.asarray(sorted(parsed), dtype=np.float64)
    timestamps = matrix[:, 0].astype(np.int64)
    if np.any(np.diff(timestamps) <= 0):
        raise ValueError(f"duplicate funding: {identity}")
    return {
        "timestamp_ms": timestamps,
        "interval_hours": matrix[:, 1].astype(np.int64),
        "rate": matrix[:, 2],
    }


def _download(task: tuple[str, str, str]) -> tuple[tuple[str, str, str], dict[str, np.ndarray], dict[str, object]]:
    kind, symbol, month = task
    url = archive_url(kind, symbol, month)
    raw = fetch(url)
    expected = parse_checksum(fetch(f"{url}.CHECKSUM"))
    if sha256_bytes(raw) != expected:
        raise ValueError(f"official checksum mismatch: {url}")
    arrays = parse_funding(raw, f"{symbol}/{month}") if kind == "funding" else parse_kline(raw, f"{symbol}/{month}")
    first_key = "timestamp_ms" if kind == "funding" else "open_time_ms"
    return task, arrays, {
        "kind": kind, "symbol": symbol, "month": month, "url": url,
        "official_zip_sha256": expected, "zip_bytes": len(raw),
        "rows": int(arrays[first_key].size),
    }


def _merge(chunks: list[dict[str, np.ndarray]], time_key: str, identity: str) -> dict[str, np.ndarray]:
    result = {key: np.concatenate([chunk[key] for chunk in chunks]) for key in chunks[0]}
    order = np.argsort(result[time_key], kind="stable")
    result = {key: value[order] for key, value in result.items()}
    if np.any(np.diff(result[time_key]) <= 0):
        raise ValueError(f"cross-month duplicate: {identity}")
    return result


def exchange_steps() -> dict[str, float]:
    payload = json.loads(fetch("https://fapi.binance.com/fapi/v1/exchangeInfo"))
    found: dict[str, float] = {}
    for row in payload.get("symbols", []):
        symbol = str(row.get("symbol", ""))
        if symbol not in FUTURES:
            continue
        lot = next((item for item in row.get("filters", []) if item.get("filterType") == "LOT_SIZE"), None)
        if lot is None:
            raise ValueError(f"missing LOT_SIZE metadata: {symbol}")
        step = float(lot["stepSize"])
        if not np.isfinite(step) or step <= 0:
            raise ValueError(f"invalid quantity step: {symbol}")
        found[symbol] = step
    if set(found) != set(FUTURES):
        raise ValueError("exchangeInfo symbol allowlist incomplete")
    return found


def acquire(output_root: Path) -> dict[str, object]:
    if output_root.exists():
        raise FileExistsError(f"output already exists: {output_root}")
    output_root.parent.mkdir(parents=True, exist_ok=True)
    partial = output_root.parent / f"{output_root.name}.partial-{uuid.uuid4().hex}"
    partial.mkdir()
    requested_months = months()
    tasks = [(kind, symbol, month) for symbol in FUTURES for kind in ("funding", "future_kline") for month in requested_months]
    tasks += [("fx_kline", FX_SYMBOL, month) for month in requested_months]
    downloaded: dict[tuple[str, str, str], dict[str, np.ndarray]] = {}
    archives: list[dict[str, object]] = []
    with ThreadPoolExecutor(max_workers=8) as executor:
        for task, arrays, record in executor.map(_download, tasks):
            downloaded[task] = arrays
            archives.append(record)
    artifacts: list[dict[str, object]] = []
    for kind, symbols, time_key in (
        ("funding", FUTURES, "timestamp_ms"),
        ("future_kline", FUTURES, "open_time_ms"),
        ("fx_kline", (FX_SYMBOL,), "open_time_ms"),
    ):
        for symbol in symbols:
            arrays = _merge([downloaded[(kind, symbol, month)] for month in requested_months], time_key, symbol)
            path = partial / f"DEVELOPMENT_{kind}_{symbol}.npz"
            np.savez_compressed(path, **arrays)
            artifacts.append({
                "kind": kind, "symbol": symbol, "relative_path": path.name,
                "sha256": sha256_file(path), "bytes": path.stat().st_size,
                "rows": int(arrays[time_key].size),
            })
    manifest = {
        "schema_version": "1.0",
        "dataset_id": "m03_lineage_013_usdt_usdc_funding_spread_development",
        "contract_sha256": CONTRACT_SHA256,
        "phase": "DEVELOPMENT_OPEN",
        "months": requested_months,
        "source": "BINANCE_OFFICIAL_CHECKSUMMED_STATIC_ARCHIVE",
        "quantity_steps": exchange_steps(),
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "credentials_used": False,
        "api_market_metadata_used": True,
        "orders_used": False,
        "prices_or_rates_2026_acquired": False,
        "test_confirmation_opened": False,
        "archives": sorted(archives, key=lambda row: (str(row["kind"]), str(row["symbol"]), str(row["month"]))),
        "artifacts": sorted(artifacts, key=lambda row: (str(row["kind"]), str(row["symbol"]))),
    }
    manifest_path = partial / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    partial.rename(output_root)
    return {
        "output_root": str(output_root), "manifest_sha256": sha256_file(output_root / "manifest.json"),
        "archive_count": len(archives), "artifact_count": len(artifacts),
        "prices_or_rates_2026_acquired": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(acquire(args.output_root), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
