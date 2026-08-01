"""Split-safe reader for the frozen B33 panels.

The source NPZ files contain all three economic splits.  ``numpy.load`` would
inflate a complete member and could therefore expose sealed values.  This
module reads NPY members as streams and stops at an exclusive split boundary.
CONFIRMATION is deliberately unsupported.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO

import numpy as np
from numpy.lib import format as npy_format


BAR_MS = 5 * 60 * 1000
DATASET_START_MS = int(datetime(2021, 12, 1, tzinfo=timezone.utc).timestamp() * 1000)
SPLIT_END_MS = {
    "DEVELOPMENT": int(datetime(2024, 1, 1, tzinfo=timezone.utc).timestamp() * 1000),
    "SELECTION": int(datetime(2025, 7, 1, tzinfo=timezone.utc).timestamp() * 1000),
}
BAR_KEYS = (
    "grid_ms",
    "open",
    "high",
    "low",
    "close",
    "quote_volume",
    "open_interest",
    "mark",
)
FUNDING_KEYS = ("funding_time_ms", "funding_rate", "funding_interval_hours")


def _header(stream: BinaryIO) -> tuple[tuple[int, ...], bool, np.dtype]:
    version = npy_format.read_magic(stream)
    if version == (1, 0):
        shape, fortran, dtype = npy_format.read_array_header_1_0(stream)
    elif version in {(2, 0), (3, 0)}:
        shape, fortran, dtype = npy_format.read_array_header_2_0(stream)
    else:
        raise ValueError(f"unsupported NPY version {version}")
    dtype = np.dtype(dtype)
    if dtype.hasobject or len(shape) != 1:
        raise ValueError("B33 split reader only accepts one-dimensional numeric arrays")
    return shape, fortran, dtype


def _read_exact(stream: BinaryIO, size: int) -> bytes:
    chunks: list[bytes] = []
    remaining = size
    while remaining:
        chunk = stream.read(remaining)
        if not chunk:
            raise EOFError(f"NPY member ended {remaining} bytes early")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _read_prefix(archive: zipfile.ZipFile, key: str, count: int) -> np.ndarray:
    with archive.open(f"{key}.npy") as stream:
        shape, fortran, dtype = _header(stream)
        if fortran and len(shape) > 1:
            raise ValueError("Fortran multi-dimensional member is unsupported")
        if count < 0 or count > shape[0]:
            raise ValueError(f"invalid prefix {count} for {key} with shape {shape}")
        payload = _read_exact(stream, count * dtype.itemsize)
    return np.frombuffer(payload, dtype=dtype, count=count).copy()


def _funding_count_before(archive: zipfile.ZipFile, cutoff_ms: int) -> int:
    """Count event timestamps without reading any rate past the split."""
    with archive.open("funding_time_ms.npy") as stream:
        shape, _fortran, dtype = _header(stream)
        if dtype.kind not in "iu" or dtype.itemsize != 8:
            raise ValueError(f"unexpected funding timestamp dtype {dtype}")
        byte_order = dtype.byteorder
        fmt = ">q" if byte_order == ">" else "<q"
        for index in range(shape[0]):
            timestamp = struct.unpack(fmt, _read_exact(stream, 8))[0]
            if timestamp >= cutoff_ms:
                return index
    return shape[0]


def extract_symbol(source: Path, cutoff_ms: int) -> dict[str, np.ndarray]:
    bar_count = (cutoff_ms - DATASET_START_MS) // BAR_MS
    if bar_count <= 0 or DATASET_START_MS + bar_count * BAR_MS != cutoff_ms:
        raise ValueError("split boundary must align exactly to the frozen five-minute grid")
    with zipfile.ZipFile(source) as archive:
        arrays = {key: _read_prefix(archive, key, int(bar_count)) for key in BAR_KEYS}
        if arrays["grid_ms"].size:
            expected = DATASET_START_MS + np.arange(bar_count, dtype=np.int64) * BAR_MS
            if not np.array_equal(arrays["grid_ms"], expected):
                raise ValueError(f"non-canonical grid in {source}")
        funding_count = _funding_count_before(archive, cutoff_ms)
        arrays.update(
            {key: _read_prefix(archive, key, funding_count) for key in FUNDING_KEYS}
        )
        if funding_count and np.any(arrays["funding_time_ms"] >= cutoff_ms):
            raise AssertionError("split reader crossed funding boundary")
    return arrays


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def extract_split(
    *, source_root: Path, output_root: Path, split: str, allow_selection: bool
) -> dict[str, object]:
    split = split.upper()
    if split not in SPLIT_END_MS:
        raise ValueError("only DEVELOPMENT and SELECTION are readable; CONFIRMATION stays sealed")
    if split == "SELECTION" and not allow_selection:
        raise PermissionError("SELECTION requires --ack-frozen after engine/floors checkpoint")
    panel_root = source_root / "panel"
    symbols = sorted(path.stem.removesuffix("_5m") for path in panel_root.glob("*_5m.npz"))
    if not symbols:
        raise FileNotFoundError(f"no B33 panels under {panel_root}")
    split_root = output_root / split.lower()
    split_root.mkdir(parents=True, exist_ok=True)
    files: dict[str, dict[str, object]] = {}
    for symbol in symbols:
        arrays = extract_symbol(panel_root / f"{symbol}_5m.npz", SPLIT_END_MS[split])
        output = split_root / f"{symbol}.npz"
        np.savez_compressed(output, **arrays)
        files[symbol] = {
            "sha256": _sha256(output),
            "bars": int(arrays["grid_ms"].size),
            "funding_events": int(arrays["funding_time_ms"].size),
        }
    return {
        "schema_version": "1.0",
        "split": split,
        "source_root": str(source_root.resolve()),
        "last_exclusive_ms": SPLIT_END_MS[split],
        "reader": "streamed_npy_prefix_v1",
        "confirmation_opened": False,
        "files": files,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=("DEVELOPMENT", "SELECTION"))
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=Path("data/derived/b33"))
    parser.add_argument("--ack-frozen", action="store_true")
    args = parser.parse_args()
    manifest = extract_split(
        source_root=args.source_root,
        output_root=args.output_root,
        split=args.split,
        allow_selection=args.ack_frozen,
    )
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
