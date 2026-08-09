"""Inventory, copy, verify and retire autonomous-alpha downloaded source copies.

The operation is deliberately two-phase.  ``copy`` writes and verifies the global copy while
leaving every source untouched.  ``remove`` is a separate command that re-verifies both sides
before unlinking only the explicitly allowlisted repository-local source files.  Historical
curated datasets outside the repository are copied but preserved as frozen-path exceptions.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from alpha_engine.shared_data import downloaded_data_root, trading_data_root  # noqa: E402


OLD_PROJECT_DATA = Path(r"C:\Users\israe\TradingData\crypto-futures-autonomous-alpha")
MANIFEST_NAME = "autonomous-alpha-shared-downloaded-data.json"


@dataclass(frozen=True)
class TreeSpec:
    dataset_id: str
    source_path: Path
    destination_relative: Path
    category: str
    provider: str
    market: str
    format_role: str
    remove_source_after_verification: bool
    preservation_note: str = ""


def _specs() -> list[TreeSpec]:
    local = REPO / "data"
    specs = [
        TreeSpec("binance_um_15m_normalized_numpy", local / "derived/intraday/raw",
                 Path("Binance/futures_um/klines/15m/normalized_numpy"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_um",
                 "normalized_numpy", True),
        TreeSpec("binance_um_15m_vendor_zip", local / "derived/intraday/raw_thin",
                 Path("Binance/futures_um/klines/15m/vendor_zip"), "DOWNLOAD_RAW",
                 "data.binance.vision", "futures_um", "vendor_zip", True),
        TreeSpec("binance_um_btc_metrics_csv", local / "derived/btc_sensors/raw/metrics",
                 Path("Binance/futures_um/metrics/5m/normalized_csv"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_um",
                 "normalized_csv", True),
        TreeSpec("binance_um_btc_funding_csv", local / "derived/btc_sensors/raw/fundingRate",
                 Path("Binance/futures_um/fundingRate/native/normalized_csv"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_um",
                 "normalized_csv", True),
        TreeSpec("binance_um_btc_premium_csv",
                 local / "derived/btc_sensors/raw/premiumIndexKlines",
                 Path("Binance/futures_um/premiumIndexKlines/1h/normalized_csv"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_um",
                 "normalized_csv", True),
        TreeSpec("binance_cm_liquidations_g021_csv",
                 local / "derived/g021_coinm_liquidations/raw",
                 Path("Binance/futures_cm/liquidationSnapshot/event/normalized_csv"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_cm",
                 "normalized_csv", True),
        TreeSpec("binance_cm_liquidations_g021b_csv",
                 local / "derived/g021b_broad_forced_flow/liquidation",
                 Path("Binance/futures_cm/liquidationSnapshot/event/normalized_csv"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_cm",
                 "normalized_csv", True),
        TreeSpec("binance_um_metrics_g021b_csv",
                 local / "derived/g021b_broad_forced_flow/metrics",
                 Path("Binance/futures_um/metrics/5m/normalized_csv"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_um",
                 "normalized_csv", True),
        TreeSpec("binance_um_5m_g021b_csv", local / "derived/g021b_broad_forced_flow/klines",
                 Path("Binance/futures_um/klines/5m/normalized_csv"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_um",
                 "normalized_csv", True),
        TreeSpec("binance_um_funding_g021b_csv",
                 local / "derived/g021b_broad_forced_flow/funding",
                 Path("Binance/futures_um/fundingRate/native/normalized_csv"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_um",
                 "normalized_csv", True),
        TreeSpec("coinbase_spot_1d_normalized_npz", local / "derived/g018_coinbase_spot",
                 Path("Coinbase/spot/candles/1d/normalized_npz"),
                 "DOWNLOAD_CURATED_REUSABLE", "api.exchange.coinbase.com", "spot",
                 "normalized_npz", True),
        TreeSpec("coinbase_spot_5m_normalized_npz", local / "derived/g023_coinbase_5m",
                 Path("Coinbase/spot/candles/5m/normalized_npz"),
                 "DOWNLOAD_CURATED_REUSABLE", "api.exchange.coinbase.com", "spot",
                 "normalized_npz", True),
        TreeSpec("binance_um_funding_normalized_numpy", local / "derived/funding",
                 Path("Binance/futures_um/fundingRate/native/normalized_numpy"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_um",
                 "normalized_numpy", True),
        TreeSpec("binance_um_premium_normalized_numpy", local / "derived/premium",
                 Path("Binance/futures_um/premiumIndexKlines/1h/normalized_numpy"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_um",
                 "normalized_numpy", True),
        TreeSpec("binance_um_book_depth_vendor_zip", local / "microstructure/bookDepth",
                 Path("Binance/futures_um/bookDepth/daily/vendor_zip"), "DOWNLOAD_RAW",
                 "data.binance.vision", "futures_um", "vendor_zip", True),
        TreeSpec("binance_um_book_ticker_vendor_zip", local / "microstructure/bookTicker",
                 Path("Binance/futures_um/bookTicker/daily/vendor_zip"), "DOWNLOAD_RAW",
                 "data.binance.vision", "futures_um", "vendor_zip", True),
        TreeSpec("binance_um_forward_1d_csv", local / "forward/1d",
                 Path("Binance/futures_um/klines/1d/normalized_csv"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_um",
                 "normalized_csv", True),
        TreeSpec("binance_um_forward_15m_csv", local / "forward/15m",
                 Path("Binance/futures_um/klines/15m/normalized_csv"),
                 "DOWNLOAD_CURATED_REUSABLE", "data.binance.vision", "futures_um",
                 "normalized_csv", True),
    ]

    bybit = (
        "lineage_003_bybit_funding",
        "lineage_005_bybit_daily_klines",
        "lineage_006_bybit_inverse_daily_klines",
        "lineage_006_bybit_inverse_funding",
        "m03_lineage_018_bybit_linear_1h_development",
    )
    binance = (
        "lineage_006_binance_cm_development_2021_2024",
        "lineage_006_binance_cm_development_2021_2024_v2_kline_repaired",
        "lineage_006_binance_cm_public_funding_development_2021_2024",
        "m03_lineage_011_btc_quarterly_basis_development",
        "m03_lineage_013_usdt_usdc_funding_spread_development",
        "m03_lineage_015_btc_partial_carry_development",
    )
    note = "historical acquisition path preserved unchanged as a scientific-reproducibility exception"
    for name in bybit:
        specs.append(TreeSpec(f"legacy_curated_{name}", OLD_PROJECT_DATA / name,
                              Path("Bybit/legacy_curated") / name,
                              "DOWNLOAD_CURATED_REUSABLE", "Bybit public API", "mixed",
                              "legacy_normalized_npz_with_manifest", False, note))
    for name in binance:
        specs.append(TreeSpec(f"legacy_curated_{name}", OLD_PROJECT_DATA / name,
                              Path("Binance/legacy_curated") / name,
                              "DOWNLOAD_CURATED_REUSABLE", "Binance public archive", "mixed",
                              "legacy_normalized_npz_with_manifest", False, note))
    return specs


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _tree_hash(records: list[dict[str, object]], key: str) -> str:
    lines = [f"{row['relative']}\t{row['bytes']}\t{row[key]}" for row in records]
    return hashlib.sha256("\n".join(sorted(lines)).encode("utf-8")).hexdigest()


def _destination(spec: TreeSpec, relative: Path) -> Path:
    return downloaded_data_root(must_exist=False) / spec.destination_relative / relative


def _source_files(spec: TreeSpec) -> list[Path]:
    if not spec.source_path.is_dir():
        return []
    return sorted(path for path in spec.source_path.rglob("*") if path.is_file())


def _existing_global_hashes(candidate_sizes: set[int]) -> dict[tuple[int, str], list[str]]:
    root = trading_data_root()
    downloaded = root / "Downloaded"
    matches: dict[tuple[int, str], list[str]] = {}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        try:
            path.relative_to(downloaded)
            continue
        except ValueError:
            pass
        size = path.stat().st_size
        if size not in candidate_sizes:
            continue
        digest = _sha256(path)
        matches.setdefault((size, digest), []).append(str(path))
    return matches


def inventory(*, copy: bool) -> dict[str, object]:
    specs = _specs()
    all_rows: list[dict[str, object]] = []
    seen_destinations: dict[str, tuple[int, str]] = {}
    for spec in specs:
        for source_path in _source_files(spec):
            relative = source_path.relative_to(spec.source_path)
            size = source_path.stat().st_size
            digest = _sha256(source_path)
            destination = _destination(spec, relative)
            key = os.path.normcase(str(destination))
            identity = (size, digest)
            if key in seen_destinations and seen_destinations[key] != identity:
                raise RuntimeError(f"destination collision with different content: {destination}")
            seen_destinations[key] = identity
            all_rows.append({
                "dataset_id": spec.dataset_id,
                "source_path": str(source_path),
                "destination_path": str(destination),
                "relative": relative.as_posix(),
                "bytes": size,
                "sha256": digest,
                "remove_source_after_verification": spec.remove_source_after_verification,
            })

    global_hashes = _existing_global_hashes({int(row["bytes"]) for row in all_rows})
    for row in all_rows:
        row["existing_global_duplicates"] = global_hashes.get(
            (int(row["bytes"]), str(row["sha256"])), []
        )
        destination = Path(str(row["destination_path"]))
        if copy:
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                if destination.stat().st_size != row["bytes"] or _sha256(destination) != row["sha256"]:
                    raise RuntimeError(f"canonical destination differs: {destination}")
                row["copy_status"] = "EXACT_DUPLICATE_CANONICAL"
            else:
                partial = destination.with_name(destination.name + f".partial-{uuid.uuid4().hex}")
                shutil.copy2(row["source_path"], partial)
                if partial.stat().st_size != row["bytes"] or _sha256(partial) != row["sha256"]:
                    partial.unlink(missing_ok=True)
                    raise RuntimeError(f"post-copy verification failed: {destination}")
                os.replace(partial, destination)
                row["copy_status"] = "UNIQUE_NEW_DATA_COPIED"
        else:
            row["copy_status"] = "NOT_COPIED_SCAN_ONLY"

    summaries = []
    by_id = {spec.dataset_id: spec for spec in specs}
    for dataset_id, spec in by_id.items():
        rows = [row for row in all_rows if row["dataset_id"] == dataset_id]
        summaries.append({
            "dataset_id": spec.dataset_id,
            "category": spec.category,
            "provider": spec.provider,
            "market": spec.market,
            "format_role": spec.format_role,
            "remove_source_after_verification": spec.remove_source_after_verification,
            "preservation_note": spec.preservation_note,
            "source_path": str(spec.source_path),
            "destination_path": str(downloaded_data_root(must_exist=False) /
                                    spec.destination_relative),
            "file_count": len(rows),
            "total_bytes": sum(int(row["bytes"]) for row in rows),
            "source_tree_sha256": _tree_hash(rows, "sha256"),
            "files_with_frozen_global_duplicates": sum(
                bool(row["existing_global_duplicates"]) for row in rows
            ),
            "copy_status_counts": {
                status: sum(row["copy_status"] == status for row in rows)
                for status in sorted({str(row["copy_status"]) for row in rows})
            },
        })

    return {
        "schema_version": "1.0",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "repository": str(REPO),
        "trading_data_root": str(trading_data_root()),
        "downloaded_root": str(downloaded_data_root(must_exist=False)),
        "mode": "COPY_AND_VERIFY" if copy else "SCAN_ONLY",
        "safety": {
            "sealed_or_confirmation_values_inspected": False,
            "other_repositories_modified": False,
            "source_deletion_performed": False,
            "legacy_external_trees_mutated": False,
        },
        "preserved_inventory_only": [
            {
                "path": str(OLD_PROJECT_DATA / "lineage_007_selection_2025"),
                "classification": "SEALED_OR_FROZEN",
                "reason": "consumed SELECTION scientific substrate; not globalized",
            },
            {
                "path": str(OLD_PROJECT_DATA / "m03_lineage_011_btc_quarterly_basis_evaluation_v1"),
                "classification": "SCIENTIFIC_EVIDENCE",
                "reason": "evaluation ledger/result, not downloaded source data",
            },
            {
                "path": str(REPO / "data/forward/g025_force_orders"),
                "classification": "SCIENTIFIC_EVIDENCE",
                "reason": "live append-only prospective forced-order tape",
            },
            {
                "path": str(OLD_PROJECT_DATA /
                            "lineage_006_binance_cm_development_2021_2024.duplicate-safe-to-delete"),
                "classification": "DIFFERENT_VERSION",
                "reason": "three NPZ files match the sibling tree but manifest.json has a different "
                          "SHA-256; preserved because tree identity is false and provenance differs",
            },
        ],
        "datasets": summaries,
        "files": all_rows,
    }


def write_manifest(payload: dict[str, object]) -> Path:
    destination = downloaded_data_root(must_exist=False) / "_manifests" / MANIFEST_NAME
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + f".partial-{uuid.uuid4().hex}")
    partial.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(partial, destination)
    return destination


def load_manifest() -> tuple[Path, dict[str, object]]:
    path = downloaded_data_root() / "_manifests" / MANIFEST_NAME
    return path, json.loads(path.read_text(encoding="utf-8"))


def verify_manifest(payload: dict[str, object]) -> dict[str, int]:
    checked = 0
    bytes_checked = 0
    for row in payload["files"]:
        destination = Path(row["destination_path"])
        if not destination.is_file():
            raise RuntimeError(f"canonical file missing: {destination}")
        if destination.stat().st_size != row["bytes"] or _sha256(destination) != row["sha256"]:
            raise RuntimeError(f"canonical file failed identity check: {destination}")
        checked += 1
        bytes_checked += int(row["bytes"])
    return {"files_verified": checked, "bytes_verified": bytes_checked}


def _allowed_removal(path: Path) -> bool:
    try:
        path.resolve().relative_to((REPO / "data").resolve())
        return True
    except ValueError:
        return False


def remove_verified_sources(payload: dict[str, object]) -> dict[str, int]:
    verify_manifest(payload)
    removed = 0
    bytes_removed = 0
    parents: set[Path] = set()
    for row in payload["files"]:
        if not row["remove_source_after_verification"]:
            continue
        source = Path(row["source_path"])
        if not _allowed_removal(source):
            raise RuntimeError(f"refusing removal outside repository data root: {source}")
        destination = Path(row["destination_path"])
        if not source.exists():
            continue
        if source.stat().st_size != row["bytes"] or _sha256(source) != row["sha256"]:
            raise RuntimeError(f"source changed after copy; refusing removal: {source}")
        if destination.stat().st_size != row["bytes"] or _sha256(destination) != row["sha256"]:
            raise RuntimeError(f"destination changed; refusing removal: {destination}")
        parents.add(source.parent)
        source.unlink()
        removed += 1
        bytes_removed += int(row["bytes"])

    stop = (REPO / "data").resolve()
    for parent in sorted(parents, key=lambda item: len(item.parts), reverse=True):
        current = parent
        while current.resolve() != stop:
            try:
                current.rmdir()
            except OSError:
                break
            current = current.parent
    payload["safety"]["source_deletion_performed"] = True
    payload["removal"] = {
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "files_removed": removed,
        "bytes_removed": bytes_removed,
        "scope": str(REPO / "data"),
    }
    return {"files_removed": removed, "bytes_removed": bytes_removed}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("scan", "copy", "verify", "remove"))
    args = parser.parse_args()
    try:
        if args.phase in {"scan", "copy"}:
            prior_path = (downloaded_data_root(must_exist=False) / "_manifests" /
                          MANIFEST_NAME)
            if prior_path.exists():
                prior = json.loads(prior_path.read_text(encoding="utf-8"))
                if prior.get("safety", {}).get("source_deletion_performed"):
                    raise RuntimeError(
                        "migration sources were already retired; use verify instead of "
                        "overwriting the completed manifest"
                    )
            payload = inventory(copy=args.phase == "copy")
            manifest = write_manifest(payload)
            result = {
                "phase": args.phase,
                "manifest": str(manifest),
                "manifest_sha256": _sha256(manifest),
                "datasets": len(payload["datasets"]),
                "files": len(payload["files"]),
                "bytes": sum(int(row["bytes"]) for row in payload["files"]),
                "files_with_frozen_global_duplicates": sum(
                    bool(row["existing_global_duplicates"]) for row in payload["files"]
                ),
            }
        else:
            manifest, payload = load_manifest()
            if args.phase == "verify":
                result = {"phase": "verify", "manifest": str(manifest),
                          **verify_manifest(payload)}
            else:
                result = {"phase": "remove", "manifest": str(manifest),
                          **remove_verified_sources(payload)}
                write_manifest(payload)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except Exception as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
