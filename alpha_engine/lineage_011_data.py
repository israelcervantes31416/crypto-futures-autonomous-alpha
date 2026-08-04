"""Acquire frozen Lineage-011 public Binance DEVELOPMENT inputs.

Only checksummed monthly archives from data.binance.vision are accepted.  ETH
and every observation from 2025 onward are structurally outside this module.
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
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np


BASE_URL = "https://data.binance.vision/data"
SPOT_SYMBOL = "BTCUSDT"
DELIVERY_SYMBOLS = (
    "BTCUSD_200925", "BTCUSD_201225", "BTCUSD_210326", "BTCUSD_210625",
    "BTCUSD_210924", "BTCUSD_211231", "BTCUSD_220325", "BTCUSD_220624",
    "BTCUSD_220930", "BTCUSD_221230", "BTCUSD_230331", "BTCUSD_230630",
    "BTCUSD_230929", "BTCUSD_231229", "BTCUSD_240329", "BTCUSD_240628",
    "BTCUSD_240927", "BTCUSD_241227",
)
SEALED_BOUNDARY_MS = int(datetime(2025, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def expiry_from_symbol(symbol: str) -> datetime:
    if symbol not in DELIVERY_SYMBOLS:
        raise ValueError(f"symbol outside frozen DEVELOPMENT allowlist: {symbol}")
    return datetime.strptime(symbol.rsplit("_", 1)[1], "%y%m%d").replace(
        hour=8, tzinfo=timezone.utc
    )


def month_range(first: str, last_inclusive: str) -> list[str]:
    start = np.datetime64(first, "M")
    stop = np.datetime64(last_inclusive, "M") + np.timedelta64(1, "M")
    return [str(value) for value in np.arange(start, stop, dtype="datetime64[M]")]


def required_months(symbol: str) -> list[str]:
    expiry = expiry_from_symbol(symbol)
    first = (expiry - timedelta(days=63)).strftime("%Y-%m")
    return month_range(first, expiry.strftime("%Y-%m"))


def archive_url(kind: str, symbol: str, month: str) -> str:
    if kind == "spot" and symbol == SPOT_SYMBOL:
        root = "spot/monthly/klines"
    elif kind == "delivery" and symbol in DELIVERY_SYMBOLS:
        root = "futures/cm/monthly/klines"
    else:
        raise ValueError("archive request outside frozen DEVELOPMENT allowlist")
    name = f"{symbol}-1h-{month}.zip"
    return f"{BASE_URL}/{root}/{symbol}/1h/{name}"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(
        url, headers={"User-Agent": "crypto-futures-autonomous-alpha/lineage-011"}
    )
    last_error: Exception | None = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                return response.read()
        except (OSError, urllib.error.URLError) as exc:
            last_error = exc
            time.sleep(0.5 * (2**attempt))
    raise RuntimeError(f"public archive request failed: {url}") from last_error


def parse_checksum(text: bytes) -> str:
    fields = text.decode("ascii").strip().split()
    if not fields or len(fields[0]) != 64:
        raise ValueError("invalid Binance checksum sidecar")
    expected = fields[0].lower()
    if any(char not in "0123456789abcdef" for char in expected):
        raise ValueError("invalid Binance checksum digest")
    return expected


def parse_kline_zip(raw: bytes, identity: str) -> dict[str, np.ndarray]:
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = [name for name in archive.namelist() if not name.endswith("/")]
        if len(members) != 1:
            raise ValueError(f"unexpected ZIP members: {identity}")
        rows = csv.reader(io.TextIOWrapper(archive.open(members[0]), encoding="utf-8"))
        parsed: list[tuple[int, float, float, float, float, float, float]] = []
        for row in rows:
            if row and row[0].lower() in {"open_time", "open time"}:
                continue
            if len(row) < 12:
                raise ValueError(f"kline schema drift: {identity}")
            timestamp = int(row[0])
            # Binance changed archives to microseconds in 2025.  That boundary
            # is sealed here, but reject it explicitly rather than guessing.
            if timestamp >= 10**15:
                raise ValueError(f"microsecond or sealed timestamp: {identity}")
            values = tuple(float(row[index]) for index in (1, 2, 3, 4, 5, 7))
            if timestamp >= SEALED_BOUNDARY_MS:
                raise ValueError(f"sealed 2025+ observation: {identity}")
            if not np.all(np.isfinite(values)) or min(values[:4]) <= 0 or min(values[4:]) < 0:
                raise ValueError(f"invalid kline value: {identity}")
            parsed.append((timestamp, *values))
    if not parsed:
        raise ValueError(f"empty kline archive: {identity}")
    parsed.sort()
    matrix = np.asarray(parsed, dtype=np.float64)
    timestamps = matrix[:, 0].astype(np.int64)
    if np.any(np.diff(timestamps) <= 0):
        raise ValueError(f"duplicate or unordered klines: {identity}")
    return {
        "open_time_ms": timestamps,
        "open": matrix[:, 1],
        "high": matrix[:, 2],
        "low": matrix[:, 3],
        "close": matrix[:, 4],
        "volume": matrix[:, 5],
        "quote_or_base_volume": matrix[:, 6],
    }


def _download(task: tuple[str, str, str]) -> tuple[tuple[str, str, str], dict[str, np.ndarray], dict[str, object]]:
    kind, symbol, month = task
    url = archive_url(kind, symbol, month)
    raw = fetch(url)
    expected = parse_checksum(fetch(f"{url}.CHECKSUM"))
    actual = sha256_bytes(raw)
    if actual != expected:
        raise ValueError(f"official checksum mismatch: {url}")
    arrays = parse_kline_zip(raw, f"{kind}/{symbol}/{month}")
    return task, arrays, {
        "kind": kind,
        "symbol": symbol,
        "month": month,
        "url": url,
        "official_zip_sha256": expected,
        "zip_bytes": len(raw),
        "rows": int(arrays["open_time_ms"].size),
    }


def _merge(chunks: list[dict[str, np.ndarray]], identity: str) -> dict[str, np.ndarray]:
    keys = tuple(chunks[0])
    merged = {key: np.concatenate([chunk[key] for chunk in chunks]) for key in keys}
    order = np.argsort(merged["open_time_ms"], kind="stable")
    merged = {key: value[order] for key, value in merged.items()}
    if np.any(np.diff(merged["open_time_ms"]) <= 0):
        raise ValueError(f"cross-month duplicate or unordered klines: {identity}")
    return merged


def acquire(output_root: Path) -> dict[str, object]:
    if output_root.exists():
        raise FileExistsError(f"output root already exists: {output_root}")
    output_root.parent.mkdir(parents=True, exist_ok=True)
    partial = output_root.parent / f"{output_root.name}.partial-{uuid.uuid4().hex}"
    partial.mkdir()
    delivery_months = {symbol: required_months(symbol) for symbol in DELIVERY_SYMBOLS}
    all_months = sorted({month for months in delivery_months.values() for month in months})
    tasks = [("spot", SPOT_SYMBOL, month) for month in all_months]
    tasks += [
        ("delivery", symbol, month)
        for symbol in DELIVERY_SYMBOLS
        for month in delivery_months[symbol]
    ]
    downloaded: dict[tuple[str, str, str], dict[str, np.ndarray]] = {}
    archives: list[dict[str, object]] = []
    with ThreadPoolExecutor(max_workers=8) as executor:
        for task, arrays, record in executor.map(_download, tasks):
            downloaded[task] = arrays
            archives.append(record)
    archives.sort(key=lambda row: (str(row["kind"]), str(row["symbol"]), str(row["month"])))

    artifacts: list[dict[str, object]] = []
    spot = _merge([downloaded[("spot", SPOT_SYMBOL, month)] for month in all_months], SPOT_SYMBOL)
    spot_path = partial / "DEVELOPMENT_BTCUSDT_1h.npz"
    np.savez_compressed(spot_path, **spot)
    artifacts.append({
        "kind": "spot", "symbol": SPOT_SYMBOL, "relative_path": spot_path.name,
        "sha256": sha256_file(spot_path), "bytes": spot_path.stat().st_size,
        "rows": int(spot["open_time_ms"].size),
    })
    for symbol in DELIVERY_SYMBOLS:
        arrays = _merge(
            [downloaded[("delivery", symbol, month)] for month in delivery_months[symbol]],
            symbol,
        )
        path = partial / f"DEVELOPMENT_{symbol}_1h.npz"
        np.savez_compressed(path, **arrays)
        artifacts.append({
            "kind": "delivery", "symbol": symbol, "relative_path": path.name,
            "sha256": sha256_file(path), "bytes": path.stat().st_size,
            "rows": int(arrays["open_time_ms"].size),
        })

    manifest: dict[str, object] = {
        "schema_version": "1.0",
        "dataset_id": "m03_lineage_011_btc_quarterly_basis_development",
        "phase": "DEVELOPMENT_OPEN",
        "contract_sha256": "29109c08f682c8edaf7466a7ed0be6cc0eeca714f2be6351b3ab14b3dc7e33dd",
        "source": "BINANCE_OFFICIAL_CHECKSUMMED_STATIC_ARCHIVE",
        "source_documentation": "https://github.com/binance/binance-public-data",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "credentials_used": False,
        "api_endpoints_used": False,
        "eth_acquired": False,
        "observations_2025_or_later_acquired": False,
        "test_confirmation": "SEALED_UNOPENED",
        "archives_retained": False,
        "archives": archives,
        "artifacts": artifacts,
    }
    manifest_path = partial / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    partial.rename(output_root)
    return {
        "output_root": str(output_root),
        "manifest_sha256": sha256_file(output_root / "manifest.json"),
        "archive_count": len(archives),
        "artifact_count": len(artifacts),
        "sealed_holdout_acquired": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(acquire(args.output_root), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
