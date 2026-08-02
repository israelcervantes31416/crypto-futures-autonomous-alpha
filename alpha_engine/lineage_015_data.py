"""Checksummed public DEVELOPMENT acquisition for Lineage-015."""

from __future__ import annotations

import argparse
import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from alpha_engine.lineage_013_data import (
    _merge,
    exchange_steps,
    fetch,
    parse_checksum,
    parse_funding,
    parse_kline,
    sha256_bytes,
    sha256_file,
)


BASE_URL = "https://data.binance.vision/data"
CONTRACT_SHA256 = "4e5da0fac4b7feaaa59cb2b90dbd61f408cb2ea73d8fdd053d768e7c4ffcd7ca"


def months() -> list[str]:
    return [
        str(value) for value in np.arange(
            np.datetime64("2020-01", "M"), np.datetime64("2025-01", "M"),
            dtype="datetime64[M]",
        )
    ]


def archive_url(kind: str, month: str) -> str:
    if month not in months():
        raise ValueError("month outside frozen DEVELOPMENT boundary")
    if kind == "spot_kline":
        return f"{BASE_URL}/spot/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{month}.zip"
    if kind == "future_kline":
        return f"{BASE_URL}/futures/um/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{month}.zip"
    if kind == "funding":
        return f"{BASE_URL}/futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-{month}.zip"
    raise ValueError("kind outside frozen allowlist")


def _download(task: tuple[str, str]) -> tuple[tuple[str, str], dict[str, np.ndarray], dict[str, object]]:
    kind, month = task
    url = archive_url(kind, month)
    raw = fetch(url)
    expected = parse_checksum(fetch(f"{url}.CHECKSUM"))
    if sha256_bytes(raw) != expected:
        raise ValueError(f"official checksum mismatch: {url}")
    arrays = parse_funding(raw, f"{kind}/{month}") if kind == "funding" else parse_kline(raw, f"{kind}/{month}")
    time_key = "timestamp_ms" if kind == "funding" else "open_time_ms"
    return task, arrays, {
        "kind": kind, "month": month, "url": url, "official_zip_sha256": expected,
        "zip_bytes": len(raw), "rows": int(arrays[time_key].size),
    }


def acquire(output_root: Path) -> dict[str, object]:
    if output_root.exists():
        raise FileExistsError(f"output exists: {output_root}")
    output_root.parent.mkdir(parents=True, exist_ok=True)
    partial = output_root.parent / f"{output_root.name}.partial-{uuid.uuid4().hex}"
    partial.mkdir()
    requested = months()
    tasks = [(kind, month) for kind in ("spot_kline", "future_kline", "funding") for month in requested]
    downloaded: dict[tuple[str, str], dict[str, np.ndarray]] = {}
    records: list[dict[str, object]] = []
    with ThreadPoolExecutor(max_workers=8) as executor:
        for task, arrays, record in executor.map(_download, tasks):
            downloaded[task] = arrays
            records.append(record)
    artifacts: list[dict[str, object]] = []
    for kind, time_key in (("spot_kline", "open_time_ms"), ("future_kline", "open_time_ms"), ("funding", "timestamp_ms")):
        arrays = _merge([downloaded[(kind, month)] for month in requested], time_key, kind)
        path = partial / f"DEVELOPMENT_{kind}_BTCUSDT.npz"
        np.savez_compressed(path, **arrays)
        artifacts.append({
            "kind": kind, "symbol": "BTCUSDT", "relative_path": path.name,
            "sha256": sha256_file(path), "bytes": path.stat().st_size,
            "rows": int(arrays[time_key].size),
        })
    step = exchange_steps()["BTCUSDT"]
    if step != 0.001:
        raise ValueError("public BTCUSDT quantity step differs from frozen contract")
    manifest = {
        "schema_version": "1.0", "dataset_id": "m03_lineage_015_btc_partial_carry_development",
        "phase": "DEVELOPMENT_OPEN", "contract_sha256": CONTRACT_SHA256,
        "months": requested, "source": "BINANCE_OFFICIAL_CHECKSUMMED_STATIC_ARCHIVE",
        "quantity_step": step, "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "credentials_used": False, "orders_used": False, "observations_2025_or_later_acquired": False,
        "selection_2026_acquired": False, "test_confirmation_opened": False,
        "archives": sorted(records, key=lambda row: (str(row["kind"]), str(row["month"]))),
        "artifacts": sorted(artifacts, key=lambda row: str(row["kind"])),
    }
    path = partial / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    partial.rename(output_root)
    return {
        "output_root": str(output_root), "manifest_sha256": sha256_file(output_root / "manifest.json"),
        "archives": len(records), "artifacts": len(artifacts), "selection_2026_acquired": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(acquire(args.output_root), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
