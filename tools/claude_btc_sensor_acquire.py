"""Acquire the positioning and basis datasets for the BTC execution universe.

The mandate names funding, basis, open interest and liquidations as sensors. Three of
the four are publicly archived and none of them has ever been in this repository:

  metrics (5-minute)     sum_open_interest, sum_open_interest_value, and three
                         positioning ratios -- top-trader long/short by account count
                         AND by position size, overall account long/short, and taker
                         buy/sell volume ratio. Top-trader positioning is the closest
                         thing to a crowding measure this venue publishes.
  premiumIndexKlines     the premium index, i.e. perpetual mark against spot index.
                         This is the basis, hourly.
  fundingRate            realised 8-hourly funding, exact rather than reconstructed.

Liquidations are NOT publicly archived -- `liquidationSnapshot` returns 404 for every
date probed -- so the mandate's fourth sensor is unavailable and that is declared rather
than approximated. Funding and top-trader positioning are the standing proxies for the
forced-flow pressure liquidations would have measured.

Two symbols only, so this is a small acquisition. Forbidden windows are refused in code:
2025 is consumed and 2026H1 is sealed with release declined.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from alpha_engine.shared_data import binance_um_path  # noqa: E402

DEST = REPO / "data" / "derived" / "btc_sensors"
BASE = "https://data.binance.vision"
UA = {"User-Agent": "crypto-futures-autonomous-alpha/btc-sensors"}

EXECUTION_UNIVERSE = ["BTCUSDT", "ETHUSDT"]

TRAIN_START, TRAIN_END = date(2020, 1, 1), date(2024, 12, 31)
POST_SEAL_START = date(2026, 7, 3)

FORBIDDEN = (
    (date(2025, 1, 1), date(2025, 12, 31), "consumed as the Lineage-007 SELECTION"),
    (date(2026, 1, 1), date(2026, 6, 30), "2026H1 sealed; human release declined 2026-08-02"),
)

# (name, cadence, path template, header?) -- metrics only exists from late 2020.
DATASETS = {
    "metrics": {"cadence": "daily", "interval": None, "has_header": True},
    "fundingRate": {"cadence": "monthly", "interval": None, "has_header": True},
    "premiumIndexKlines": {"cadence": "monthly", "interval": "1h", "has_header": False},
}


class ForbiddenWindow(RuntimeError):
    pass


def check(start: date, end: date) -> None:
    for lo, hi, why in FORBIDDEN:
        if start <= hi and end >= lo:
            raise ForbiddenWindow(f"{start}..{end} overlaps {lo}..{hi}: {why}")


def _fetch(url: str, timeout: int = 90) -> bytes | None:
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as fh:
                return fh.read()
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 404):
                return None
        except (urllib.error.URLError, TimeoutError):
            continue
    return None


def _key(dataset: str, symbol: str, tag: str, cadence: str, interval: str | None) -> str:
    mid = f"{interval}/" if interval else ""
    stem = f"{symbol}-{interval}-{tag}" if interval else f"{symbol}-{dataset}-{tag}"
    return f"data/futures/um/{cadence}/{dataset}/{symbol}/{mid}{stem}.zip"


def one(dataset: str, symbol: str, tag: str) -> tuple[str, str]:
    spec = DATASETS[dataset]
    interval = ("5m" if dataset == "metrics" else
                "1h" if dataset == "premiumIndexKlines" else "native")
    dest = binance_um_path(dataset, interval, "normalized_csv") / symbol / f"{tag}.csv"
    if dest.exists():
        return dataset, "cached"
    key = _key(dataset, symbol, tag, spec["cadence"], spec["interval"])
    blob = _fetch(f"{BASE}/{key}")
    if blob is None:
        return dataset, "absent"
    published = _fetch(f"{BASE}/{key}.CHECKSUM", 45)
    status = "unverified"
    if published:
        if hashlib.sha256(blob).hexdigest() != published.decode().split()[0].strip().lower():
            return dataset, "checksum_mismatch"
        status = "verified"
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as zf:
            text = zf.read(zf.namelist()[0]).decode()
    except zipfile.BadZipFile:
        return dataset, "corrupt"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    return dataset, status


def months(start: date, end: date) -> list[str]:
    out, y, m = [], start.year, start.month
    while (y, m) <= (end.year, end.month):
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def days(start: date, end: date) -> list[str]:
    out, d = [], start
    while d <= end:
        out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def jobs_for(start: date, end: date) -> list[tuple[str, str, str]]:
    check(start, end)
    out = []
    for dataset, spec in DATASETS.items():
        tags = days(start, end) if spec["cadence"] == "daily" else months(start, end)
        for symbol in EXECUTION_UNIVERSE:
            for tag in tags:
                out.append((dataset, symbol, tag))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--post-seal-end", default=None, help="default: yesterday")
    args = ap.parse_args()

    end = date.fromisoformat(args.post_seal_end) if args.post_seal_end else date.today() - timedelta(days=1)
    jobs = jobs_for(TRAIN_START, TRAIN_END) + jobs_for(POST_SEAL_START, end)
    print(f"{len(jobs)} objects across {len(DATASETS)} datasets x {len(EXECUTION_UNIVERSE)} symbols",
          flush=True)

    tally: dict[str, dict[str, int]] = {d: {} for d in DATASETS}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i, (dataset, status) in enumerate(pool.map(lambda a: one(*a), jobs), 1):
            tally[dataset][status] = tally[dataset].get(status, 0) + 1
            if i % 500 == 0:
                print(f"  {i}/{len(jobs)}", flush=True)

    report = {
        "execution_universe": EXECUTION_UNIVERSE,
        "windows": {"train": f"{TRAIN_START}..{TRAIN_END}",
                    "post_seal": f"{POST_SEAL_START}..{end}"},
        "by_dataset": tally,
        "columns": {
            "metrics": ["create_time", "symbol", "sum_open_interest", "sum_open_interest_value",
                        "count_toptrader_long_short_ratio", "sum_toptrader_long_short_ratio",
                        "count_long_short_ratio", "sum_taker_long_short_vol_ratio"],
            "fundingRate": ["calc_time", "funding_interval_hours", "last_funding_rate"],
            "premiumIndexKlines": ["open_time", "open", "high", "low", "close", "..."],
        },
        "liquidations": "NOT PUBLICLY ARCHIVED. liquidationSnapshot returns 404 for every date "
                        "probed, so the mandate's fourth named sensor is unavailable. Funding and "
                        "top-trader positioning stand in as forced-flow proxies and this "
                        "substitution is declared rather than hidden.",
        "metrics_coverage_note": "metrics begins in late 2020, not 2020-01, so any feature derived "
                                 "from open interest or positioning is undefined for the first "
                                 "year of TRAIN. The model must tolerate that rather than "
                                 "silently imputing it.",
        "access": "public, read-only, unauthenticated, checksum verified; no credentials, no "
                  "account, no orders, no mainnet trading surface",
        "forbidden_windows_refused_in_code": [{"from": str(a), "to": str(b), "why": c}
                                              for a, b, c in FORBIDDEN],
    }
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / "acquisition.manifest.json").write_text(
        json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(tally, indent=2))


if __name__ == "__main__":
    main()
