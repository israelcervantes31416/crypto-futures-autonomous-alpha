"""Acquire checksummed Binance static public DEVELOPMENT archives.

This module never calls a Binance API host.  It downloads immutable monthly ZIP
files and adjacent checksums from data.binance.vision.
"""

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
SYMBOL_PAIRS = {
    "BTCUSD_PERP": "BTCUSDT",
    "ETHUSD_PERP": "ETHUSDT",
    "XRPUSD_PERP": "XRPUSDT",
}
START_MONTH = "2021-01"
FUNDING_START_MONTH = "2022-07"
END_MONTH_EXCLUSIVE = "2025-01"
MAX_WORKERS = 8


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
        url, headers={"User-Agent": "crypto-futures-autonomous-alpha/static-data"}
    )
    last_error: Exception | None = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except (OSError, urllib.error.URLError) as exc:
            last_error = exc
            time.sleep(0.5 * (2**attempt))
    raise RuntimeError(f"static archive request failed: {url}") from last_error


def _month_range(start: str, end_exclusive: str) -> list[str]:
    start_month = np.datetime64(start, "M")
    end_month = np.datetime64(end_exclusive, "M")
    return [
        str(value)
        for value in np.arange(start_month, end_month, dtype="datetime64[M]")
    ]


def _archive_url(kind: str, symbol: str, month: str) -> str:
    if kind == "funding":
        name = f"{symbol}-fundingRate-{month}.zip"
        return f"{BASE_URL}/futures/cm/monthly/fundingRate/{symbol}/{name}"
    if kind == "inverse_kline":
        name = f"{symbol}-1d-{month}.zip"
        return f"{BASE_URL}/futures/cm/monthly/klines/{symbol}/1d/{name}"
    if kind == "inverse_kline_daily":
        name = f"{symbol}-1d-{month}.zip"
        return f"{BASE_URL}/futures/cm/daily/klines/{symbol}/1d/{name}"
    if kind == "spot_kline":
        name = f"{symbol}-1d-{month}.zip"
        return f"{BASE_URL}/spot/monthly/klines/{symbol}/1d/{name}"
    raise ValueError(f"unknown static archive kind: {kind}")


def _download_archive(task: tuple[str, str, str]) -> tuple[tuple[str, str, str], list[list[str]], dict[str, object]]:
    kind, symbol, month = task
    url = _archive_url(kind, symbol, month)
    raw = _fetch(url)
    checksum_text = _fetch(f"{url}.CHECKSUM").decode("ascii").strip()
    expected = checksum_text.split()[0].lower()
    actual = _sha256_bytes(raw)
    if actual != expected:
        raise ValueError(f"Binance static checksum mismatch: {url}")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = [name for name in archive.namelist() if not name.endswith("/")]
        if len(names) != 1:
            raise ValueError(f"unexpected static ZIP members: {url}")
        text = archive.read(names[0]).decode("utf-8")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ValueError(f"empty static archive: {url}")
    record = {
        "kind": kind,
        "symbol": symbol,
        "month": month,
        "url": url,
        "zip_sha256": actual,
        "zip_bytes": len(raw),
        "rows_including_header": len(rows),
    }
    return task, rows, record


def _parse_kline(rows: list[list[str]], identity: str) -> dict[int, tuple[float, ...]]:
    result: dict[int, tuple[float, ...]] = {}
    for row in rows:
        if row[0].lower() in {"open_time", "open time"}:
            continue
        if len(row) < 12:
            raise ValueError(f"static kline schema drift: {identity}")
        timestamp = int(row[0])
        values = tuple(float(row[index]) for index in (1, 2, 3, 4, 5, 7))
        if not np.all(np.isfinite(values)) or min(values[:4]) <= 0.0:
            raise ValueError(f"invalid static kline: {identity}")
        previous = result.setdefault(timestamp, values)
        if previous != values:
            raise ValueError(f"conflicting static kline duplicate: {identity}")
    return result


def _parse_funding(rows: list[list[str]], identity: str) -> dict[int, float]:
    if rows[0][:3] != ["calc_time", "funding_interval_hours", "last_funding_rate"]:
        raise ValueError(f"static funding schema drift: {identity}")
    result: dict[int, float] = {}
    for row in rows[1:]:
        if len(row) < 3:
            raise ValueError(f"static funding row drift: {identity}")
        timestamp = int(row[0])
        value = float(row[2])
        if not np.isfinite(value):
            raise ValueError(f"invalid static funding: {identity}")
        previous = result.setdefault(timestamp, value)
        if previous != value:
            raise ValueError(f"conflicting static funding duplicate: {identity}")
    return result


def _ordered_arrays(rows: dict[int, tuple[float, ...]]) -> dict[str, np.ndarray]:
    ordered = sorted(rows)
    if not ordered or np.any(np.diff(np.asarray(ordered, dtype=np.int64)) <= 0):
        raise ValueError("invalid ordered static kline series")
    matrix = np.asarray([rows[value] for value in ordered], dtype=np.float64)
    return {
        "open_time_ms": np.asarray(ordered, dtype=np.int64),
        "open": matrix[:, 0],
        "high": matrix[:, 1],
        "low": matrix[:, 2],
        "close": matrix[:, 3],
        "volume": matrix[:, 4],
        "quote_or_base_volume": matrix[:, 5],
    }


def acquire(output_root: Path) -> dict[str, object]:
    if output_root.exists():
        raise FileExistsError(f"static output root already exists: {output_root}")
    output_root.parent.mkdir(parents=True, exist_ok=True)
    partial = output_root.parent / f"{output_root.name}.partial-{uuid.uuid4().hex}"
    partial.mkdir()
    kline_months = _month_range(START_MONTH, END_MONTH_EXCLUSIVE)
    funding_months = _month_range(FUNDING_START_MONTH, END_MONTH_EXCLUSIVE)
    tasks: list[tuple[str, str, str]] = []
    for inverse_symbol, spot_symbol in SYMBOL_PAIRS.items():
        tasks.extend(("inverse_kline", inverse_symbol, month) for month in kline_months)
        tasks.extend(("spot_kline", spot_symbol, month) for month in kline_months)
        tasks.extend(("funding", inverse_symbol, month) for month in funding_months)

    downloaded: dict[tuple[str, str, str], list[list[str]]] = {}
    archive_records: list[dict[str, object]] = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        for task, rows, record in executor.map(_download_archive, tasks):
            downloaded[task] = rows
            archive_records.append(record)
    archive_records.sort(key=lambda row: (str(row["kind"]), str(row["symbol"]), str(row["month"])))

    artifacts: list[dict[str, object]] = []
    for inverse_symbol, spot_symbol in SYMBOL_PAIRS.items():
        inverse_rows: dict[int, tuple[float, ...]] = {}
        spot_rows: dict[int, tuple[float, ...]] = {}
        funding_rows: dict[int, float] = {}
        for month in kline_months:
            for kind, symbol, target in (
                ("inverse_kline", inverse_symbol, inverse_rows),
                ("spot_kline", spot_symbol, spot_rows),
            ):
                parsed = _parse_kline(downloaded[(kind, symbol, month)], f"{kind}/{symbol}/{month}")
                for timestamp, values in parsed.items():
                    previous = target.setdefault(timestamp, values)
                    if previous != values:
                        raise ValueError(f"cross-month kline duplicate conflict: {symbol}")
        for month in funding_months:
            parsed_funding = _parse_funding(
                downloaded[("funding", inverse_symbol, month)],
                f"funding/{inverse_symbol}/{month}",
            )
            for timestamp, value in parsed_funding.items():
                previous = funding_rows.setdefault(timestamp, value)
                if previous != value:
                    raise ValueError(f"cross-month funding duplicate conflict: {inverse_symbol}")
        inverse = _ordered_arrays(inverse_rows)
        spot = _ordered_arrays(spot_rows)
        funding_times = np.asarray(sorted(funding_rows), dtype=np.int64)
        if funding_times.size == 0 or np.any(np.diff(funding_times) <= 0):
            raise ValueError(f"invalid static funding series: {inverse_symbol}")
        path = partial / f"DEVELOPMENT_{inverse_symbol}.npz"
        np.savez_compressed(
            path,
            inverse_symbol=np.asarray(inverse_symbol),
            spot_symbol=np.asarray(spot_symbol),
            spot_open_time_ms=spot["open_time_ms"],
            spot_open=spot["open"],
            spot_low=spot["low"],
            spot_quote_volume=spot["quote_or_base_volume"],
            inverse_open_time_ms=inverse["open_time_ms"],
            inverse_open=inverse["open"],
            inverse_high=inverse["high"],
            inverse_contract_volume=inverse["volume"],
            inverse_base_volume=inverse["quote_or_base_volume"],
            funding_timestamp_ms=funding_times,
            funding_rate=np.asarray([funding_rows[value] for value in funding_times]),
        )
        artifacts.append(
            {
                "inverse_symbol": inverse_symbol,
                "spot_symbol": spot_symbol,
                "relative_path": path.name,
                "sha256": _sha256(path),
                "bytes": path.stat().st_size,
                "spot_days": int(spot["open_time_ms"].size),
                "inverse_days": int(inverse["open_time_ms"].size),
                "funding_events": int(funding_times.size),
                "first_funding_timestamp_ms": int(funding_times[0]),
                "last_funding_timestamp_ms": int(funding_times[-1]),
            }
        )

    manifest: dict[str, object] = {
        "schema_version": "1.0",
        "dataset_id": "m03_lineage_006_binance_static_cm_development_2021_2024",
        "phase": "DEVELOPMENT_OPEN",
        "source": "BINANCE_OFFICIAL_STATIC_PUBLIC_ARCHIVE",
        "base_url": BASE_URL,
        "source_documentation": "https://github.com/binance/binance-public-data/blob/master/README.md",
        "requested_months": [START_MONTH, END_MONTH_EXCLUSIVE],
        "funding_archive_months": [FUNDING_START_MONTH, END_MONTH_EXCLUSIVE],
        "symbol_pairs": SYMBOL_PAIRS,
        "credentials_used": False,
        "api_endpoints_used": False,
        "order_endpoints_used": False,
        "mainnet_execution_used": False,
        "sealed_holdout_acquired": False,
        "b10_validation_policy": "CONSUMED_PROHIBITED_NOT_READ",
        "b10_test_confirmation": "SEALED_UNOPENED",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "archives": archive_records,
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    result = acquire(args.output_root)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
