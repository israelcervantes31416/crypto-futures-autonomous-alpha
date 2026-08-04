"""One-shot sealed-data adapter for the frozen Lineage-007 2025 SELECTION."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import subprocess
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np

from alpha_engine.binance_public_funding import fetch_symbol
from alpha_engine.binance_static_data import (
    BASE_URL as STATIC_BASE_URL,
    _fetch as fetch_static,
    _parse_funding,
    _sha256,
    _sha256_bytes,
)
from alpha_engine.lineage_005_carry_replay import DAY_MS
from alpha_engine.lineage_006_binance_replay import (
    _crosscheck_static_funding,
    _daily_funding,
    load_panel as load_development_panel,
)
from alpha_engine.lineage_007_freeze import build as build_freeze
from alpha_engine.lineage_007_selection_contract import evaluate_selection


FREEZE_SHA256 = "5d591fa4835bdf944ee495b1fea377c3f928dba167b077bd5c8afc0a10406433"
AUTHORIZATION_SHA256 = (
    "5501acbcd9d4da3f3c41807767f32d3378b7833434ad30befb3090ceef5c86ea"
)
SYMBOL_PAIRS = {
    "BTCUSD_PERP": "BTCUSDT",
    "ETHUSD_PERP": "ETHUSDT",
    "XRPUSD_PERP": "XRPUSDT",
}
SYMBOLS = tuple(SYMBOL_PAIRS)
START_MS = 1_735_689_600_000
END_MS_EXCLUSIVE = 1_767_225_600_000
BOUNDARY_DAY_MS = END_MS_EXCLUSIVE
WARMUP_DAYS = 28
WARMUP_START_MS = START_MS - WARMUP_DAYS * DAY_MS
MONTHS = tuple(str(value) for value in np.arange("2025-01", "2026-01", dtype="datetime64[M]"))
BOUNDARY_DATE = "2026-01-01"
MAX_WORKERS = 8
STATIC_MANIFEST_SHA256 = (
    "e1c278a559dfbe9769af988dcec20ebaebbcbfd90927ad35439ddb315760345f"
)
FUNDING_MANIFEST_SHA256 = (
    "d598009aa0a060865be7d0b9a31b01a9e1888ab87051dc9ae0cdf25a75b83a6b"
)
RESULT_RELATIVE_PATH = Path("artifacts/results/m03_lineage_007_selection_2025.json")
CONSUMED_RELATIVE_PATH = Path(
    "artifacts/freezes/m03_lineage_007_selection_2025_consumed.json"
)

PANEL_FIELDS = (
    "spot_open",
    "spot_turnover_usd",
    "inverse_open",
    "inverse_high",
    "inverse_contract_volume",
    "inverse_base_volume",
    "funding_total",
    "funding_after_open",
)


def _git(root: Path, *args: str) -> str:
    process = subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return process.stdout.strip()


def _canonical_json_sha256(value: dict[str, object]) -> str:
    encoded = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _archive_url(kind: str, symbol: str, period: str) -> str:
    if kind == "spot_monthly":
        name = f"{symbol}-1d-{period}.zip"
        return f"{STATIC_BASE_URL}/spot/monthly/klines/{symbol}/1d/{name}"
    if kind == "inverse_monthly":
        name = f"{symbol}-1d-{period}.zip"
        return f"{STATIC_BASE_URL}/futures/cm/monthly/klines/{symbol}/1d/{name}"
    if kind == "funding_monthly":
        name = f"{symbol}-fundingRate-{period}.zip"
        return f"{STATIC_BASE_URL}/futures/cm/monthly/fundingRate/{symbol}/{name}"
    if kind == "spot_boundary":
        name = f"{symbol}-1d-{period}.zip"
        return f"{STATIC_BASE_URL}/spot/daily/klines/{symbol}/1d/{name}"
    if kind == "inverse_boundary":
        name = f"{symbol}-1d-{period}.zip"
        return f"{STATIC_BASE_URL}/futures/cm/daily/klines/{symbol}/1d/{name}"
    raise ValueError(f"unsupported selection archive kind: {kind}")


def selection_tasks() -> tuple[tuple[str, str, str], ...]:
    tasks: list[tuple[str, str, str]] = []
    for inverse_symbol, spot_symbol in SYMBOL_PAIRS.items():
        tasks.extend(("spot_monthly", spot_symbol, month) for month in MONTHS)
        tasks.extend(("inverse_monthly", inverse_symbol, month) for month in MONTHS)
        tasks.extend(("funding_monthly", inverse_symbol, month) for month in MONTHS)
        tasks.append(("spot_boundary", spot_symbol, BOUNDARY_DATE))
        tasks.append(("inverse_boundary", inverse_symbol, BOUNDARY_DATE))
    return tuple(tasks)


def _download_archive(
    task: tuple[str, str, str],
    transport: Callable[[str], bytes] = fetch_static,
) -> tuple[tuple[str, str, str], list[list[str]], dict[str, object]]:
    kind, symbol, period = task
    url = _archive_url(kind, symbol, period)
    raw = transport(url)
    checksum_raw = transport(f"{url}.CHECKSUM")
    try:
        expected = checksum_raw.decode("ascii").strip().split()[0].lower()
    except (UnicodeDecodeError, IndexError) as exc:
        raise ValueError(f"invalid selection checksum: {url}") from exc
    actual = _sha256_bytes(raw)
    if actual != expected:
        raise ValueError(f"selection archive checksum mismatch: {url}")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = [name for name in archive.namelist() if not name.endswith("/")]
        if len(names) != 1:
            raise ValueError(f"unexpected selection ZIP members: {url}")
        text = archive.read(names[0]).decode("utf-8")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ValueError(f"empty selection archive: {url}")
    return (
        task,
        rows,
        {
            "kind": kind,
            "symbol": symbol,
            "period": period,
            "url": url,
            "zip_sha256": actual,
            "checksum_response_sha256": _sha256_bytes(checksum_raw),
            "zip_bytes": len(raw),
            "rows_including_header": len(rows),
        },
    )


def _parse_kline_rows(
    rows: list[list[str]], *, identity: str, spot_microseconds: bool
) -> dict[int, tuple[float, ...]]:
    parsed: dict[int, tuple[float, ...]] = {}
    for row in rows:
        if row[0].lower() in {"open_time", "open time"}:
            continue
        if len(row) < 12:
            raise ValueError(f"selection kline schema drift: {identity}")
        raw_timestamp = int(row[0])
        if spot_microseconds:
            if raw_timestamp < 1_000_000_000_000_000 or raw_timestamp % 1000:
                raise ValueError(f"unexpected 2025 spot timestamp unit: {identity}")
            timestamp = raw_timestamp // 1000
        else:
            if raw_timestamp >= 1_000_000_000_000_000:
                raise ValueError(f"unexpected COIN-M timestamp unit: {identity}")
            timestamp = raw_timestamp
        values = tuple(float(row[index]) for index in (1, 2, 3, 4, 5, 7))
        if not np.all(np.isfinite(values)) or min(values[:4]) <= 0.0:
            raise ValueError(f"invalid selection kline: {identity}")
        previous = parsed.setdefault(timestamp, values)
        if previous != values:
            raise ValueError(f"conflicting selection kline duplicate: {identity}")
    return parsed


def _merge_unique(target: dict[int, object], source: dict[int, object], identity: str) -> None:
    for timestamp, value in source.items():
        previous = target.setdefault(timestamp, value)
        if previous != value:
            raise ValueError(f"conflicting cross-archive selection row: {identity}")


def _ordered_kline(
    rows: dict[int, tuple[float, ...]], expected_days: np.ndarray, identity: str
) -> dict[str, np.ndarray]:
    timestamps = np.asarray(sorted(rows), dtype=np.int64)
    if not np.array_equal(timestamps, expected_days):
        missing = np.setdiff1d(expected_days, timestamps)
        extra = np.setdiff1d(timestamps, expected_days)
        raise ValueError(
            f"selection kline coverage mismatch {identity}: "
            f"missing={missing.tolist()} extra={extra.tolist()}"
        )
    matrix = np.asarray([rows[int(timestamp)] for timestamp in timestamps])
    return {
        "timestamp_ms": timestamps,
        "open": matrix[:, 0],
        "high": matrix[:, 1],
        "volume": matrix[:, 4],
        "quote_or_base_volume": matrix[:, 5],
    }


def _write_json_once(path: Path, value: dict[str, object]) -> str:
    if path.exists():
        raise FileExistsError(f"one-shot output exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return _sha256(path)


def _verify_frozen_files(root: Path, freeze: dict[str, object]) -> None:
    for group in ("code_allowlist", "spec_allowlist", "test_allowlist"):
        for row in freeze[group]:
            path = root / str(row["path"])
            if not path.is_file() or _sha256(path) != row["sha256"]:
                raise ValueError(f"frozen allowlist mismatch: {row['path']}")
    for row in freeze["authoritative_results"].values():
        path = root / str(row["path"])
        if not path.is_file() or _sha256(path) != row["sha256"]:
            raise ValueError(f"frozen result mismatch: {row['path']}")


def preflight(
    *,
    root: Path,
    expected_opening_commit: str,
    authorization_record: Path,
    selection_root: Path,
    development_static_root: Path,
    development_funding_root: Path,
) -> dict[str, object]:
    root = root.resolve()
    authorization_record = authorization_record.resolve()
    selection_root = selection_root.resolve()
    result_path = root / RESULT_RELATIVE_PATH
    consumed_path = root / CONSUMED_RELATIVE_PATH

    if _git(root, "status", "--porcelain"):
        raise PermissionError("SELECTION requires a clean committed worktree")
    opening_commit = _git(root, "rev-parse", "HEAD")
    if opening_commit != expected_opening_commit:
        raise ValueError("opening Git commit does not match explicit preflight commit")
    if _sha256(authorization_record) != AUTHORIZATION_SHA256:
        raise PermissionError("human authorization record hash mismatch")
    if result_path.exists() or consumed_path.exists() or selection_root.exists():
        raise FileExistsError("Lineage-007 SELECTION was already opened or recorded")
    partials = list(selection_root.parent.glob(f"{selection_root.name}.partial-*"))
    if partials:
        raise FileExistsError(f"partial prior Lineage-007 opening exists: {partials}")
    if not development_static_root.is_dir() or not development_funding_root.is_dir():
        raise FileNotFoundError("checksummed DEVELOPMENT warmup roots are missing")
    if _sha256(development_static_root / "manifest.json") != STATIC_MANIFEST_SHA256:
        raise ValueError("DEVELOPMENT static manifest drift")
    if _sha256(development_funding_root / "manifest.json") != FUNDING_MANIFEST_SHA256:
        raise ValueError("DEVELOPMENT funding manifest drift")

    freeze_path = root / "artifacts/freezes/m03_lineage_007_selection_2025_freeze.json"
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    if freeze.get("freeze_sha256") != FREEZE_SHA256 or freeze != build_freeze(root):
        raise ValueError("canonical selection freeze does not rebuild exactly")
    if freeze.get("phase") != "AWAITING_SELECTION_AUTHORIZATION":
        raise PermissionError("freeze is not awaiting selection authorization")
    if freeze["selection_data_contract"].get("status") != "SEALED_UNACQUIRED":
        raise PermissionError("selection data is not sealed and unacquired")
    _verify_frozen_files(root, freeze)
    return {
        "opening_git_commit": opening_commit,
        "authorization_record": str(authorization_record),
        "authorization_record_sha256": AUTHORIZATION_SHA256,
        "freeze_sha256": FREEZE_SHA256,
        "freeze_file_sha256": _sha256(freeze_path),
        "frozen_contract_sha256": _canonical_json_sha256(freeze),
    }


def acquire_selection_data(selection_root: Path, opening: dict[str, object]) -> dict[str, object]:
    if selection_root.exists():
        raise FileExistsError(f"selection data root exists: {selection_root}")
    selection_root.parent.mkdir(parents=True, exist_ok=True)
    partial = selection_root.parent / f"{selection_root.name}.partial-{uuid.uuid4().hex}"
    partial.mkdir()
    _write_json_once(
        partial / "opening_started.json",
        {
            "phase": "SELECTION_2025_OPENING_STARTED",
            "opened_utc": datetime.now(timezone.utc).isoformat(),
            **opening,
        },
    )

    downloaded: dict[tuple[str, str, str], list[list[str]]] = {}
    archives: list[dict[str, object]] = []
    tasks = selection_tasks()
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        for task, rows, record in executor.map(_download_archive, tasks):
            downloaded[task] = rows
            archives.append(record)
    archives.sort(key=lambda row: (str(row["kind"]), str(row["symbol"]), str(row["period"])))

    expected_days = np.arange(
        START_MS, BOUNDARY_DAY_MS + DAY_MS, DAY_MS, dtype=np.int64
    )
    artifacts: list[dict[str, object]] = []
    request_pages: list[dict[str, object]] = []
    static_api_matches = 0

    for inverse_symbol, spot_symbol in SYMBOL_PAIRS.items():
        spot_rows: dict[int, tuple[float, ...]] = {}
        inverse_rows: dict[int, tuple[float, ...]] = {}
        static_funding: dict[int, float] = {}
        for month in MONTHS:
            _merge_unique(
                spot_rows,
                _parse_kline_rows(
                    downloaded[("spot_monthly", spot_symbol, month)],
                    identity=f"spot/{spot_symbol}/{month}",
                    spot_microseconds=True,
                ),
                f"spot/{spot_symbol}",
            )
            _merge_unique(
                inverse_rows,
                _parse_kline_rows(
                    downloaded[("inverse_monthly", inverse_symbol, month)],
                    identity=f"inverse/{inverse_symbol}/{month}",
                    spot_microseconds=False,
                ),
                f"inverse/{inverse_symbol}",
            )
            _merge_unique(
                static_funding,
                _parse_funding(
                    downloaded[("funding_monthly", inverse_symbol, month)],
                    f"funding/{inverse_symbol}/{month}",
                ),
                f"funding/{inverse_symbol}",
            )
        _merge_unique(
            spot_rows,
            _parse_kline_rows(
                downloaded[("spot_boundary", spot_symbol, BOUNDARY_DATE)],
                identity=f"spot/{spot_symbol}/{BOUNDARY_DATE}",
                spot_microseconds=True,
            ),
            f"spot/{spot_symbol}/boundary",
        )
        _merge_unique(
            inverse_rows,
            _parse_kline_rows(
                downloaded[("inverse_boundary", inverse_symbol, BOUNDARY_DATE)],
                identity=f"inverse/{inverse_symbol}/{BOUNDARY_DATE}",
                spot_microseconds=False,
            ),
            f"inverse/{inverse_symbol}/boundary",
        )
        spot = _ordered_kline(spot_rows, expected_days, spot_symbol)
        inverse = _ordered_kline(inverse_rows, expected_days, inverse_symbol)

        static_times = np.asarray(sorted(static_funding), dtype=np.int64)
        if static_times.size == 0 or np.any(np.diff(static_times) <= 0):
            raise ValueError(f"invalid static selection funding: {inverse_symbol}")
        if int(static_times[0]) < START_MS or int(static_times[-1]) >= END_MS_EXCLUSIVE:
            raise ValueError(f"static funding outside 2025 selection: {inverse_symbol}")
        static_rates = np.asarray(
            [static_funding[int(timestamp)] for timestamp in static_times], dtype=np.float64
        )
        api_times, api_rates, mark_prices, pages = fetch_symbol(
            inverse_symbol, start_ms=START_MS, end_ms_exclusive=END_MS_EXCLUSIVE
        )
        matches = _crosscheck_static_funding(
            static_times, static_rates, api_times, api_rates
        )
        static_api_matches += matches
        request_pages.extend({"symbol": inverse_symbol, **page} for page in pages)

        path = partial / f"SELECTION_{inverse_symbol}.npz"
        np.savez_compressed(
            path,
            inverse_symbol=np.asarray(inverse_symbol),
            spot_symbol=np.asarray(spot_symbol),
            spot_open_time_ms=spot["timestamp_ms"],
            spot_open=spot["open"],
            spot_quote_volume=spot["quote_or_base_volume"],
            inverse_open_time_ms=inverse["timestamp_ms"],
            inverse_open=inverse["open"],
            inverse_high=inverse["high"],
            inverse_contract_volume=inverse["volume"],
            inverse_base_volume=inverse["quote_or_base_volume"],
            funding_timestamp_ms=api_times,
            funding_rate=api_rates,
            funding_mark_price=mark_prices,
            static_funding_timestamp_ms=static_times,
            static_funding_rate=static_rates,
        )
        artifacts.append(
            {
                "inverse_symbol": inverse_symbol,
                "spot_symbol": spot_symbol,
                "relative_path": path.name,
                "sha256": _sha256(path),
                "bytes": path.stat().st_size,
                "scored_days": 365,
                "boundary_days": 1,
                "api_funding_events": int(api_times.size),
                "static_funding_events": int(static_times.size),
                "static_api_exact_matches": matches,
                "first_api_funding_timestamp_ms": int(api_times[0]),
                "last_api_funding_timestamp_ms": int(api_times[-1]),
            }
        )

    manifest: dict[str, object] = {
        "schema_version": "1.0",
        "dataset_id": "m03_lineage_007_binance_selection_2025",
        "phase": "SELECTION_DATA_ACQUIRED_ONCE",
        "source": [
            "BINANCE_OFFICIAL_CHECKSUMMED_STATIC_ARCHIVE",
            "BINANCE_PUBLIC_GET_DAPI_V1_FUNDING_RATE",
        ],
        "source_documentation": [
            "https://github.com/binance/binance-public-data/blob/master/README.md",
            "https://developers.binance.com/en/docs/llms.txt",
        ],
        "score_period_ms": [START_MS, END_MS_EXCLUSIVE],
        "boundary_open_ms": BOUNDARY_DAY_MS,
        "symbols": list(SYMBOLS),
        "symbol_pairs": SYMBOL_PAIRS,
        "credentials_used": False,
        "account_endpoints_used": False,
        "order_endpoints_used": False,
        "mainnet_execution_used": False,
        "selection_holdout_acquired": True,
        "selection_open_once": True,
        "imputation_used": False,
        "static_api_exact_matches": static_api_matches,
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "opening": opening,
        "archives": archives,
        "request_pages": request_pages,
        "artifacts": artifacts,
    }
    _write_json_once(partial / "manifest.json", manifest)
    partial.rename(selection_root)
    return manifest


def build_selection_panel(
    *,
    selection_root: Path,
    development_static_root: Path,
    development_funding_root: Path,
) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray], int, dict[str, object]]:
    warm_days, symbols, warm_panel, warm_metadata = load_development_panel(
        development_static_root,
        development_funding_root,
        replay_start_ms=WARMUP_START_MS,
    )
    expected_warm_days = np.arange(WARMUP_START_MS, START_MS, DAY_MS, dtype=np.int64)
    if not np.array_equal(warm_days, expected_warm_days):
        raise ValueError("selection warmup coverage drift")
    if tuple(str(symbol) for symbol in symbols) != SYMBOLS:
        raise ValueError("selection warmup universe drift")

    manifest_path = selection_root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("phase") != "SELECTION_DATA_ACQUIRED_ONCE":
        raise PermissionError("selection manifest phase drift")
    if manifest.get("imputation_used") or not manifest.get("selection_holdout_acquired"):
        raise PermissionError("selection manifest integrity flags invalid")
    if tuple(manifest.get("symbols", ())) != SYMBOLS:
        raise ValueError("selection manifest universe drift")

    selection_days = np.arange(
        START_MS, BOUNDARY_DAY_MS + DAY_MS, DAY_MS, dtype=np.int64
    )
    shape = (selection_days.size, len(SYMBOLS))
    selection_panel = {
        field: np.full(shape, np.nan, dtype=np.float64) for field in PANEL_FIELDS
    }
    artifacts = {str(row["inverse_symbol"]): row for row in manifest["artifacts"]}
    overlap = 0
    for column, symbol in enumerate(SYMBOLS):
        artifact = artifacts[symbol]
        path = selection_root / str(artifact["relative_path"])
        if _sha256(path) != artifact["sha256"]:
            raise ValueError(f"selection artifact checksum mismatch: {symbol}")
        with np.load(path, allow_pickle=False) as source:
            if not np.array_equal(source["spot_open_time_ms"], selection_days):
                raise ValueError(f"selection spot coverage drift: {symbol}")
            if not np.array_equal(source["inverse_open_time_ms"], selection_days):
                raise ValueError(f"selection inverse coverage drift: {symbol}")
            selection_panel["spot_open"][:, column] = source["spot_open"]
            selection_panel["spot_turnover_usd"][:, column] = source[
                "spot_quote_volume"
            ]
            selection_panel["inverse_open"][:, column] = source["inverse_open"]
            selection_panel["inverse_high"][:, column] = source["inverse_high"]
            selection_panel["inverse_contract_volume"][:, column] = source[
                "inverse_contract_volume"
            ]
            selection_panel["inverse_base_volume"][:, column] = source[
                "inverse_base_volume"
            ]
            api_times = source["funding_timestamp_ms"]
            api_rates = source["funding_rate"]
            static_times = source["static_funding_timestamp_ms"]
            static_rates = source["static_funding_rate"]
        overlap += _crosscheck_static_funding(
            static_times, static_rates, api_times, api_rates
        )
        totals, after_open = _daily_funding(api_times, api_rates, selection_days)
        selection_panel["funding_total"][:, column] = totals
        selection_panel["funding_after_open"][:, column] = after_open

    for field, values in selection_panel.items():
        if not np.all(np.isfinite(values)):
            raise ValueError(f"non-finite selection panel field: {field}")
    if np.any(selection_panel["funding_total"][-1] != 0.0):
        raise ValueError("2026 boundary contains forbidden funding")

    days = np.concatenate([warm_days, selection_days])
    panel = {
        field: np.concatenate([warm_panel[field], selection_panel[field]], axis=0)
        for field in PANEL_FIELDS
    }
    return (
        days,
        symbols,
        panel,
        warm_days.size,
        {
            "warmup": warm_metadata,
            "selection_manifest_sha256": _sha256(manifest_path),
            "selection_static_api_exact_matches": overlap,
            "total_days_including_warmup_and_boundary": int(days.size),
        },
    )


def execute_once(
    *,
    root: Path,
    expected_opening_commit: str,
    authorization_record: Path,
    selection_root: Path,
    development_static_root: Path,
    development_funding_root: Path,
) -> dict[str, object]:
    root = root.resolve()
    selection_root = selection_root.resolve()
    development_static_root = development_static_root.resolve()
    development_funding_root = development_funding_root.resolve()
    result_path = root / RESULT_RELATIVE_PATH
    consumed_path = root / CONSUMED_RELATIVE_PATH

    opening = preflight(
        root=root,
        expected_opening_commit=expected_opening_commit,
        authorization_record=authorization_record,
        selection_root=selection_root,
        development_static_root=development_static_root,
        development_funding_root=development_funding_root,
    )
    acquire_selection_data(selection_root, opening)
    days, symbols, panel, score_start_row, panel_metadata = build_selection_panel(
        selection_root=selection_root,
        development_static_root=development_static_root,
        development_funding_root=development_funding_root,
    )
    evaluation = evaluate_selection(
        days=days,
        symbols=symbols,
        panel=panel,
        score_start_row=score_start_row,
    )
    passed = bool(evaluation["selection_passed"])
    result: dict[str, object] = {
        "schema_version": "1.0",
        "phase": "SELECTION_2025_CONSUMED",
        "lineage_id": "M03-LINEAGE-007-CAUSAL-FUNDING-HYSTERESIS",
        "qualification_status": (
            "AWAITING_CONFIRMATION_AUTHORIZATION"
            if passed
            else "NO_PASS_LINEAGE_CLOSED_DEVELOPMENT_CONTINUES"
        ),
        "selection_passed": passed,
        "opening": opening,
        "panel_metadata": panel_metadata,
        "evaluation": evaluation,
        "candidate_parameters_changed": False,
        "retuning_against_2025_allowed": False,
        "sealed_files_opened": 1,
        "test_confirmation": "SEALED_UNOPENED",
        "credentials_used": False,
        "account_endpoints_used": False,
        "order_endpoints_used": False,
        "mainnet_execution_used": False,
        "persistent_process_used": False,
        "independent_cross_agent_reproduction": "PENDING",
        "evaluated_utc": datetime.now(timezone.utc).isoformat(),
    }
    result_sha = _write_json_once(result_path, result)
    selection_manifest_path = selection_root / "manifest.json"
    consumed: dict[str, object] = {
        "schema_version": "1.0",
        "record_id": "M03-LINEAGE-007-SELECTION-2025-CONSUMED-001",
        "status": (
            "CONSUMED_PASS_AWAITING_CONFIRMATION_AUTHORIZATION"
            if passed
            else "CONSUMED_NO_PASS_LINEAGE_CLOSED"
        ),
        "freeze_sha256": FREEZE_SHA256,
        "authorization_record_sha256": AUTHORIZATION_SHA256,
        "opening_git_commit": opening["opening_git_commit"],
        "selection_data_manifest_sha256": _sha256(selection_manifest_path),
        "selection_result_path": RESULT_RELATIVE_PATH.as_posix(),
        "selection_result_sha256": result_sha,
        "selection_passed": passed,
        "candidate_parameters_changed": False,
        "retuning_against_consumed_holdout": False,
        "test_confirmation": "SEALED_UNOPENED",
        "independent_cross_agent_reproduction": "PENDING",
    }
    consumed_sha = _write_json_once(consumed_path, consumed)
    return {
        "selection_passed": passed,
        "qualification_status": result["qualification_status"],
        "result_path": str(result_path),
        "result_sha256": result_sha,
        "consumed_record_path": str(consumed_path),
        "consumed_record_sha256": consumed_sha,
        "selection_data_manifest_sha256": consumed[
            "selection_data_manifest_sha256"
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--expected-opening-commit", required=True)
    parser.add_argument("--authorization-record", type=Path, required=True)
    parser.add_argument("--selection-root", type=Path, required=True)
    parser.add_argument("--development-static-root", type=Path, required=True)
    parser.add_argument("--development-funding-root", type=Path, required=True)
    args = parser.parse_args()
    print(
        json.dumps(
            execute_once(
                root=args.root,
                expected_opening_commit=args.expected_opening_commit,
                authorization_record=args.authorization_record,
                selection_root=args.selection_root,
                development_static_root=args.development_static_root,
                development_funding_root=args.development_funding_root,
            ),
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
