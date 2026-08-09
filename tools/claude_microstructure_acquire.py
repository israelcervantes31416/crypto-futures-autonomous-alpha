"""Acquire public Binance microstructure archives to validate the cost model.

Every economic number this project has produced rests on an assumed cost model:
1 bp half-spread baseline, 2 bp adverse, and a liquidity bound of 0.25% of the
trailing 10th-percentile execution volume standing in for available depth. Neither
assumption has ever been checked against a real quote or a real order book, and
the traded universe includes names like TRBUSDT, KAVAUSDT and WAVESUSDT where a
1 bp half-spread is not obviously plausible.

Two archives answer this cheaply:

  bookDepth   periodic depth snapshots at percentage offsets from mid, roughly
              0.4 MB per symbol-day regardless of liquidity -- validates the
              liquidity bound and the impact model
  bookTicker  every best bid/ask update, 5-140 MB per symbol-day -- gives the
              actual quoted spread, so it is taken only for a small sample

Public, read-only, unauthenticated. No credentials, no account, no orders, no
mainnet trading surface. Official CHECKSUM files are verified whenever present,
and a manifest with sizes and SHA-256 is written so the acquisition is
reproducible. Data lands under data/, which is gitignored.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = "https://data.binance.vision"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from alpha_engine.shared_data import binance_um_path  # noqa: E402

MANIFEST = REPO / "data" / "microstructure" / "manifest.json"

# Spans the liquidity spectrum of the universe the candidate actually trades.
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "ADAUSDT", "DOGEUSDT", "LINKUSDT",
           "FTMUSDT", "TRBUSDT", "KAVAUSDT", "SNXUSDT", "WAVESUSDT", "XRPUSDT"]
BOOKTICKER_SAMPLE = ["BTCUSDT", "SOLUSDT", "FTMUSDT", "TRBUSDT", "KAVAUSDT", "WAVESUSDT"]


def fetch(url: str, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "claude-code-research/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as fh:
        return fh.read()


def listing(prefix: str) -> dict[str, int]:
    out, token = {}, None
    while True:
        url = f"{S3}?delimiter=/&prefix={prefix}"
        if token:
            url += f"&marker={token}"
        root = ET.fromstring(fetch(url, 60))
        keys = root.findall(f"{NS}Contents")
        for c in keys:
            out[c.find(f"{NS}Key").text] = int(c.find(f"{NS}Size").text)
        if root.find(f"{NS}IsTruncated") is not None and \
                root.find(f"{NS}IsTruncated").text == "true" and keys:
            token = keys[-1].find(f"{NS}Key").text
        else:
            return out


def acquire(dataset: str, symbol: str, dates: list[str], manifest: list) -> None:
    for date in dates:
        name = f"{symbol}-{dataset}-{date}.zip"
        key = f"data/futures/um/daily/{dataset}/{symbol}/{name}"
        target = binance_um_path(dataset, "daily", "vendor_zip") / symbol / name
        if target.exists():
            manifest.append({"dataset": dataset, "symbol": symbol, "date": date,
                             "file": name, "bytes": target.stat().st_size,
                             "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                             "checksum_verified": "cached"})
            continue
        try:
            blob = fetch(f"{BASE}/{key}")
        except urllib.error.HTTPError as exc:
            print(f"    {name}: HTTP {exc.code}, skipped")
            continue
        digest = hashlib.sha256(blob).hexdigest()

        verified = "absent"
        try:
            official = fetch(f"{BASE}/{key}.CHECKSUM", 60).decode().split()[0].strip()
            verified = "MATCH" if official == digest else "MISMATCH"
            if verified == "MISMATCH":
                print(f"    {name}: CHECKSUM MISMATCH, refusing to keep")
                continue
        except urllib.error.HTTPError:
            pass

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob)
        manifest.append({"dataset": dataset, "symbol": symbol, "date": date,
                         "file": name, "bytes": len(blob), "sha256": digest,
                         "checksum_verified": verified})
        print(f"    {name}: {len(blob)/1e6:6.1f} MB  checksum {verified}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default="2023-06")
    ap.add_argument("--depth-days", type=int, default=14)
    ap.add_argument("--ticker-days", type=int, default=3)
    ap.add_argument("--manifest", default=None)
    args = ap.parse_args()

    dates = [f"{args.month}-{d:02d}" for d in range(1, args.depth_days + 1)]
    ticker_dates = dates[:args.ticker_days]
    manifest: list = []

    print(f"bookDepth: {len(SYMBOLS)} symbols x {len(dates)} days")
    for sym in SYMBOLS:
        print(f"  {sym}")
        acquire("bookDepth", sym, dates, manifest)

    print(f"\nbookTicker: {len(BOOKTICKER_SAMPLE)} symbols x {len(ticker_dates)} days")
    for sym in BOOKTICKER_SAMPLE:
        print(f"  {sym}")
        acquire("bookTicker", sym, ticker_dates, manifest)

    total = sum(m["bytes"] for m in manifest)
    verified = sum(1 for m in manifest if m["checksum_verified"] == "MATCH")
    print(f"\n{len(manifest)} files, {total/1e6:.1f} MB, {verified} checksum-verified")

    payload = {
        "source": "https://data.binance.vision/data/futures/um/daily",
        "access": "public, read-only, unauthenticated; no credentials, account, orders or mainnet trading surface",
        "purpose": "validate the assumed 1-2 bp half-spread cost model and the liquidity bound "
                   "against real quotes and real book depth",
        "month": args.month,
        "files": manifest,
        "total_bytes": total,
        "checksum_verified": verified,
    }
    out = Path(args.manifest) if args.manifest else MANIFEST
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(f"manifest written to {out}")


if __name__ == "__main__":
    main()
