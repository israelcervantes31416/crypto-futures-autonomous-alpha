"""Acquire frozen G021 COIN-M liquidation snapshots from Binance public data.

Public, unauthenticated, read-only. The guard refuses any host, prefix, symbol or
date outside the committed DEVELOPMENT contract. Missing archive objects remain
missing and are recorded; they are never replaced or interpreted as zero.
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import io
import json
import sys
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alpha_engine.shared_data import binance_cm_liquidation_path  # noqa: E402

MANIFEST = ROOT / "artifacts" / "results" / "g021_coinm_acquisition_manifest.json"
HOST = "data.binance.vision"
PREFIX = "/data/futures/cm/daily/liquidationSnapshot"
SYMBOLS = (
    "BTCUSD_PERP", "ETHUSD_PERP", "BNBUSD_PERP", "SOLUSD_PERP", "XRPUSD_PERP",
    "ADAUSD_PERP", "DOGEUSD_PERP", "LINKUSD_PERP", "AVAXUSD_PERP", "LTCUSD_PERP",
)
FIRST = date(2023, 6, 25)
LAST = date(2023, 12, 31)


def guarded_url(symbol: str, day: date, suffix: str = "") -> str:
    if symbol not in SYMBOLS:
        raise ValueError(f"symbol outside frozen G021 scope: {symbol}")
    if not (FIRST <= day <= LAST) or day.year >= 2024:
        raise ValueError(f"date outside DEVELOPMENT: {day.isoformat()}")
    filename = f"{symbol}-liquidationSnapshot-{day.isoformat()}.zip{suffix}"
    url = f"https://{HOST}{PREFIX}/{symbol}/{filename}"
    parsed = urlparse(url)
    if parsed.hostname != HOST or not parsed.path.startswith(f"{PREFIX}/{symbol}/"):
        raise ValueError("host/prefix guard failed")
    return url


def fetch(url: str) -> bytes | None:
    parsed = urlparse(url)
    if parsed.hostname != HOST or not parsed.path.startswith(PREFIX + "/"):
        raise ValueError("refusing unguarded URL")
    request = Request(url, headers={"User-Agent": "crypto-futures-autonomous-alpha-g021/1"})
    try:
        with urlopen(request, timeout=30) as response:
            return response.read()
    except Exception as error:
        code = getattr(error, "code", None)
        if code == 404:
            return None
        raise


def acquire_one(symbol: str, day: date) -> dict[str, object]:
    zip_url = guarded_url(symbol, day)
    checksum_url = guarded_url(symbol, day, ".CHECKSUM")
    checksum_bytes = fetch(checksum_url)
    zip_bytes = fetch(zip_url)
    if checksum_bytes is None and zip_bytes is None:
        return {"symbol": symbol, "date": day.isoformat(), "status": "MISSING"}
    if checksum_bytes is None or zip_bytes is None:
        raise RuntimeError(f"partial archive/checksum publication for {symbol} {day}")
    checksum_line = checksum_bytes.decode("ascii").strip()
    expected = checksum_line.split()[0].lower()
    actual = hashlib.sha256(zip_bytes).hexdigest()
    if expected != actual:
        raise RuntimeError(f"checksum mismatch for {symbol} {day}")
    with ZipFile(io.BytesIO(zip_bytes)) as archive:
        members = [name for name in archive.namelist() if not name.endswith("/")]
        if len(members) != 1 or not members[0].lower().endswith(".csv"):
            raise RuntimeError(f"unexpected ZIP members for {symbol} {day}: {members}")
        csv_bytes = archive.read(members[0])
    target = binance_cm_liquidation_path() / symbol
    target.mkdir(parents=True, exist_ok=True)
    (target / f"{day.isoformat()}.csv").write_bytes(csv_bytes)
    return {
        "symbol": symbol,
        "date": day.isoformat(),
        "status": "VERIFIED",
        "zip_sha256": actual,
        "csv_sha256": hashlib.sha256(csv_bytes).hexdigest(),
        "bytes": len(csv_bytes),
    }


def main() -> int:
    days = []
    current = FIRST
    while current <= LAST:
        days.append(current)
        current += timedelta(days=1)
    tasks = [(symbol, day) for symbol in SYMBOLS for day in days]
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        futures = [pool.submit(acquire_one, symbol, day) for symbol, day in tasks]
        for index, future in enumerate(concurrent.futures.as_completed(futures), 1):
            results.append(future.result())
            if index % 250 == 0:
                print(f"checked {index}/{len(tasks)} objects")
    results.sort(key=lambda item: (item["symbol"], item["date"]))
    verified = [item for item in results if item["status"] == "VERIFIED"]
    missing = [item for item in results if item["status"] == "MISSING"]
    manifest = {
        "id": "G021-COINM-LIQUIDATION-ACQUISITION",
        "contract": "artifacts/freezes/g021_coinm_forced_flow_contract.json",
        "provider": "Binance public data archive",
        "access": "public read-only unauthenticated; no credentials, account or orders",
        "host": HOST,
        "prefix": PREFIX,
        "window": {"first": FIRST.isoformat(), "last_inclusive": LAST.isoformat()},
        "symbols": list(SYMBOLS),
        "requested_objects": len(tasks),
        "verified_objects": len(verified),
        "missing_objects": len(missing),
        "verified_csv_bytes": sum(int(item["bytes"]) for item in verified),
        "schema_headers": sorted({
            (binance_cm_liquidation_path() / item["symbol"] /
             f"{item['date']}.csv").read_text(
                encoding="utf-8-sig", errors="strict").splitlines()[0]
            for item in verified
        }),
        "objects": results,
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({key: manifest[key] for key in (
        "requested_objects", "verified_objects", "missing_objects", "verified_csv_bytes",
        "schema_headers",
    )}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
