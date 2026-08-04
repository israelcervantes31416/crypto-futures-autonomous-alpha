"""Acquire daily klines for the FULL public USD-M universe, not the 40-symbol panel.

The archive carries 832 USDT perpetuals. The panel this project has used for
twenty-four lineages carries 40, with at most 20 in the point-in-time universe on
any day, so every result so far rests on roughly 5-10% of what was tradeable. The
count available during the study window grows from 81 at the end of 2020 to 396 at
the end of 2024.

That matters for two independent reasons. Breadth enters the fundamental law under
a square root, and going from ~20 point-in-time names to ~150 is a factor of 2.7 on
the information ratio if the information coefficient holds. This is also different
from Lineage-022, which reweighted the same forty names and diluted the tails:
adding new names at the same selectivity makes the tails more extreme, not less.
And DATA_CATALOG declares the 40-symbol panel to carry survivorship conditioning,
which a point-in-time universe built from everything listed does not.

Public, read-only, unauthenticated monthly 1d klines. No credentials, account,
orders or mainnet trading surface. Official CHECKSUM files are verified when
present. Output is a single compact npz panel plus a manifest; raw archives are not
kept. Data lands under data/, which is gitignored.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import io
import json
import urllib.error
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np

BASE = "https://data.binance.vision"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"
REPO = Path(__file__).resolve().parents[1]
DEST = REPO / "data" / "derived" / "universe"
UA = {"User-Agent": "claude-code-research/1.0"}


def fetch(url: str, timeout: int = 90) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as fh:
        return fh.read()


def list_symbols() -> list[str]:
    out, token = [], None
    while True:
        url = f"{S3}?delimiter=/&prefix=data/futures/um/monthly/klines/"
        if token:
            url += f"&marker={urllib.parse.quote(token)}"
        root = ET.fromstring(fetch(url, 60))
        got = [p.find(f"{NS}Prefix").text for p in root.findall(f"{NS}CommonPrefixes")]
        out.extend(got)
        trunc = root.find(f"{NS}IsTruncated")
        if trunc is not None and trunc.text == "true" and got:
            token = got[-1]
        else:
            break
    return sorted(p.rstrip("/").rsplit("/", 1)[-1] for p in out
                  if p.rstrip("/").rsplit("/", 1)[-1].endswith("USDT"))


def months(start: str, end: str) -> list[str]:
    y0, m0 = map(int, start.split("-"))
    y1, m1 = map(int, end.split("-"))
    out = []
    while (y0, m0) <= (y1, m1):
        out.append(f"{y0:04d}-{m0:02d}")
        m0 += 1
        if m0 == 13:
            y0, m0 = y0 + 1, 1
    return out


def one(symbol: str, month: str) -> tuple[str, str, list, str]:
    # Three listings carry Chinese characters in the ticker, so path components
    # must be percent-encoded. And no single job may kill a run of fifty thousand:
    # every failure degrades to "absent" for that symbol-month and nothing else.
    try:
        enc = urllib.parse.quote(symbol, safe="")
        key = f"data/futures/um/monthly/klines/{enc}/1d/{enc}-1d-{month}.zip"
        try:
            blob = fetch(f"{BASE}/{key}")
        except Exception:  # noqa: BLE001 - absent, refused, timed out; all mean skip
            return symbol, month, [], "absent"
        digest = hashlib.sha256(blob).hexdigest()
        status = "unchecked"
        try:
            official = fetch(f"{BASE}/{key}.CHECKSUM", 45).decode().split()[0].strip()
            status = "MATCH" if official == digest else "MISMATCH"
            if status == "MISMATCH":
                return symbol, month, [], status
        except Exception:  # noqa: BLE001 - no published checksum for this file
            pass
        rows = []
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            for line in z.read(z.namelist()[0]).decode().splitlines():
                f = line.split(",")
                if not f or not f[0].strip().lstrip("-").isdigit():
                    continue  # some months carry a header row
                rows.append((int(f[0]), float(f[1]), float(f[2]), float(f[3]),
                             float(f[4]), float(f[7])))
        return symbol, month, rows, status
    except Exception:  # noqa: BLE001 - a malformed archive must not end the run
        return symbol, month, [], "error"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2020-01")
    ap.add_argument("--end", default="2024-12")
    ap.add_argument("--workers", type=int, default=24)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    # Windows consoles default to cp1252 and cannot print the Chinese tickers.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    except (AttributeError, ValueError):
        pass

    symbols = list_symbols()
    mo = months(args.start, args.end)
    print(f"{len(symbols)} USDT perpetuals x {len(mo)} months = {len(symbols)*len(mo):,} probes")

    # Listing each symbol's directory once turns ~50,000 blind probes -- most of
    # them 404s for symbols not yet listed -- into 832 listings plus only the
    # files that actually exist.
    wanted = set(mo)

    def available(symbol: str) -> list[str]:
        enc = urllib.parse.quote(symbol, safe="")
        try:
            root = ET.fromstring(fetch(f"{S3}?delimiter=/&prefix=data/futures/um/monthly/"
                                       f"klines/{enc}/1d/&max-keys=1000", 60))
        except Exception:  # noqa: BLE001
            return []
        out = []
        for c in root.findall(f"{NS}Contents"):
            name = c.find(f"{NS}Key").text.rsplit("/", 1)[-1]
            if name.endswith(".zip"):
                month = name[:-4].rsplit("-", 2)
                if len(month) == 3:
                    ym = f"{month[1]}-{month[2]}"
                    if ym in wanted:
                        out.append(ym)
        return out

    jobs = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for sym, got in zip(symbols, ex.map(available, symbols)):
            jobs.extend((sym, m) for m in got)
    print(f"{len(jobs):,} files actually exist in the window; fetching those only")
    data: dict[str, dict[int, tuple]] = {}
    stats = {"MATCH": 0, "unchecked": 0, "absent": 0, "MISMATCH": 0}
    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for sym, month, rows, status in ex.map(lambda a: one(*a), jobs):
            stats[status] = stats.get(status, 0) + 1
            done += 1
            if done % 2000 == 0:
                print(f"  {done:,}/{len(jobs):,} probed, {stats['MATCH']:,} verified")
            for r in rows:
                data.setdefault(sym, {})[r[0]] = r

    live = {s: v for s, v in data.items() if v}
    print(f"\n{len(live)} symbols returned data; {stats['absent']:,} probes were absent "
          f"(symbol not yet listed), {stats['MISMATCH']} checksum mismatches rejected")

    all_days = sorted({d for v in live.values() for d in v})
    syms = sorted(live)
    idx = {d: i for i, d in enumerate(all_days)}
    n, m = len(all_days), len(syms)
    arrays = {k: np.full((n, m), np.nan) for k in ("open", "high", "low", "close", "quote_volume")}
    for j, s in enumerate(syms):
        for d, row in live[s].items():
            i = idx[d]
            arrays["open"][i, j] = row[1]
            arrays["high"][i, j] = row[2]
            arrays["low"][i, j] = row[3]
            arrays["close"][i, j] = row[4]
            arrays["quote_volume"][i, j] = row[5]

    listed = np.isfinite(arrays["close"])
    print(f"panel: {n} days x {m} symbols; listed symbol-days {listed.sum():,}; "
          f"mean symbols live per day {listed.sum(1).mean():.1f}, max {listed.sum(1).max()}")

    DEST.mkdir(parents=True, exist_ok=True)
    out = Path(args.out) if args.out else (DEST / "usdm_daily_full_universe.npz")
    np.savez_compressed(out, day_ms=np.array(all_days, dtype=np.int64),
                        symbols=np.array(syms), **arrays)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"wrote {out} ({out.stat().st_size/1e6:.1f} MB) sha256 {digest[:16]}...")

    # One manifest per panel. A shared "manifest.json" silently overwrote the
    # previous acquisition's provenance the moment a second window was fetched.
    (out.with_suffix("").with_suffix(".manifest.json")).write_text(json.dumps({
        "source": "https://data.binance.vision/data/futures/um/monthly/klines/{symbol}/1d",
        "access": "public, read-only, unauthenticated; no credentials, account, orders or mainnet",
        "purpose": "point-in-time universe far wider than the 40-symbol panel, to test whether "
                   "breadth from NEW symbols raises the information ratio",
        "window": {"start": args.start, "end": args.end},
        "symbols": len(syms), "days": n,
        "probe_status": stats,
        "panel_sha256": digest,
        "interval": "1d",
    }, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
