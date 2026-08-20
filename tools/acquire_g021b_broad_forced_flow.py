"""Acquire the 23 incremental symbols frozen by G021B.

Only public Binance archive objects in 2023 DEVELOPMENT are reachable. Each
stored CSV is extracted from a ZIP whose published SHA-256 was verified.
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import io
import json
import sys
from datetime import date, timedelta
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import broad_forced_flow_paths  # noqa: E402

MANIFEST = ROOT / "artifacts" / "results" / "g021b_acquisition_manifest.json"
HOST = "data.binance.vision"
FIRST = date(2023, 6, 25)
LAST = date(2023, 12, 31)
NEW_SYMBOLS = (
    "AAVEUSDT", "ALGOUSDT", "APEUSDT", "APTUSDT", "ATOMUSDT", "AXSUSDT",
    "BCHUSDT", "DOTUSDT", "EGLDUSDT", "EOSUSDT", "ETCUSDT", "FILUSDT",
    "FTMUSDT", "GMTUSDT", "MANAUSDT", "MATICUSDT", "NEARUSDT", "OPUSDT",
    "ROSEUSDT", "RUNEUSDT", "SANDUSDT", "UNIUSDT", "XLMUSDT",
)


def object_path(kind: str, symbol: str, period: str) -> str:
    if symbol not in NEW_SYMBOLS:
        raise ValueError(f"symbol outside G021B incremental scope: {symbol}")
    if not period.startswith("2023-"):
        raise ValueError(f"period outside DEVELOPMENT: {period}")
    if kind == "liquidation":
        day = date.fromisoformat(period)
        if not FIRST <= day <= LAST:
            raise ValueError(f"date outside frozen window: {period}")
        cm = symbol.replace("USDT", "USD_PERP")
        return f"/data/futures/cm/daily/liquidationSnapshot/{cm}/{cm}-liquidationSnapshot-{period}.zip"
    if kind == "metrics":
        day = date.fromisoformat(period)
        if not FIRST <= day <= LAST:
            raise ValueError(f"date outside frozen window: {period}")
        return f"/data/futures/um/daily/metrics/{symbol}/{symbol}-metrics-{period}.zip"
    if kind == "klines":
        return f"/data/futures/um/monthly/klines/{symbol}/5m/{symbol}-5m-{period}.zip"
    if kind == "funding":
        return f"/data/futures/um/monthly/fundingRate/{symbol}/{symbol}-fundingRate-{period}.zip"
    raise ValueError(f"unknown kind: {kind}")


def guarded_url(path: str, checksum: bool = False) -> str:
    url = f"https://{HOST}{path}{'.CHECKSUM' if checksum else ''}"
    parsed = urlparse(url)
    if parsed.hostname != HOST or not parsed.path.startswith("/data/futures/") or "2024-" in parsed.path:
        raise ValueError("host/path/year guard failed")
    return url


def fetch(url: str) -> bytes | None:
    request = Request(url, headers={"User-Agent": "crypto-futures-autonomous-alpha-g021b/1"})
    try:
        with urlopen(request, timeout=40) as response:
            return response.read()
    except HTTPError as error:
        if error.code == 404:
            return None
        raise


def acquire_one(task: tuple[str, str, str]) -> dict[str, object]:
    kind, symbol, period = task
    path = object_path(kind, symbol, period)
    checksum_bytes = fetch(guarded_url(path, True))
    zip_bytes = fetch(guarded_url(path))
    if checksum_bytes is None and zip_bytes is None:
        return {"kind": kind, "symbol": symbol, "period": period, "status": "MISSING"}
    if checksum_bytes is None or zip_bytes is None:
        raise RuntimeError(f"partial publication: {kind} {symbol} {period}")
    expected = checksum_bytes.decode("ascii").strip().split()[0].lower()
    actual = hashlib.sha256(zip_bytes).hexdigest()
    if expected != actual:
        raise RuntimeError(f"checksum mismatch: {kind} {symbol} {period}")
    with ZipFile(io.BytesIO(zip_bytes)) as archive:
        members = [member for member in archive.namelist() if not member.endswith("/")]
        if len(members) != 1 or not members[0].lower().endswith(".csv"):
            raise RuntimeError(f"unexpected ZIP: {kind} {symbol} {period} {members}")
        csv_bytes = archive.read(members[0])
    target = broad_forced_flow_paths()[kind] / symbol
    target.mkdir(parents=True, exist_ok=True)
    (target / f"{period}.csv").write_bytes(csv_bytes)
    return {
        "kind": kind, "symbol": symbol, "period": period, "status": "VERIFIED",
        "zip_sha256": actual, "csv_sha256": hashlib.sha256(csv_bytes).hexdigest(),
        "bytes": len(csv_bytes),
    }


def main() -> int:
    days = []
    current = FIRST
    while current <= LAST:
        days.append(current.isoformat())
        current += timedelta(days=1)
    months = [f"2023-{month:02d}" for month in range(6, 13)]
    tasks = []
    for symbol in NEW_SYMBOLS:
        tasks.extend((kind, symbol, day) for kind in ("liquidation", "metrics") for day in days)
        tasks.extend((kind, symbol, month) for kind in ("klines", "funding") for month in months)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        futures = [pool.submit(acquire_one, task) for task in tasks]
        for index, future in enumerate(concurrent.futures.as_completed(futures), 1):
            results.append(future.result())
            if index % 500 == 0:
                print(f"checked {index}/{len(tasks)} objects")
    results.sort(key=lambda item: (item["kind"], item["symbol"], item["period"]))
    by_kind = {}
    for kind in ("liquidation", "metrics", "klines", "funding"):
        selected = [item for item in results if item["kind"] == kind]
        by_kind[kind] = {
            "requested": len(selected),
            "verified": sum(item["status"] == "VERIFIED" for item in selected),
            "missing": sum(item["status"] == "MISSING" for item in selected),
            "csv_bytes": sum(int(item.get("bytes", 0)) for item in selected),
        }
    manifest = {
        "id": "G021B-BROAD-FORCED-FLOW-ACQUISITION",
        "contract": "artifacts/freezes/g021b_broad_forced_flow_contract.json",
        "access": "public read-only unauthenticated; no credentials, account or orders",
        "host": HOST,
        "window": {"first": FIRST.isoformat(), "last_inclusive": LAST.isoformat()},
        "incremental_symbols": list(NEW_SYMBOLS),
        "by_kind": by_kind,
        "objects": results,
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(by_kind, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
