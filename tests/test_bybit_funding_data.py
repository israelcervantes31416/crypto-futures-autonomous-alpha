from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from alpha_engine import bybit_funding_data


class BybitFundingDataTests(unittest.TestCase):
    def test_fetch_symbol_paginates_backwards_and_sorts(self) -> None:
        def fake_request(params: dict[str, str | int]) -> dict[str, object]:
            cursor = int(params["endTime"])
            timestamps = [400, 300] if cursor >= 400 else [200, 100]
            return {
                "retCode": 0,
                "result": {
                    "category": "linear",
                    "list": [
                        {
                            "symbol": "BTCUSDT",
                            "fundingRate": str(timestamp / 1_000_000),
                            "fundingRateTimestamp": str(timestamp),
                        }
                        for timestamp in timestamps
                    ],
                },
            }

        with (
            patch.object(bybit_funding_data, "_request", side_effect=fake_request),
            patch.object(bybit_funding_data, "REQUEST_DELAY_SECONDS", 0.0),
        ):
            result = bybit_funding_data.fetch_symbol("BTCUSDT", 100, 501)
        np.testing.assert_array_equal(result["timestamp_ms"], [100, 200, 300, 400])
        np.testing.assert_allclose(result["funding_rate"], [0.0001, 0.0002, 0.0003, 0.0004])

    def test_acquire_writes_manifest_and_checksummed_symbol_files(self) -> None:
        arrays = {
            "timestamp_ms": np.asarray([100, 200], dtype=np.int64),
            "funding_rate": np.asarray([0.0001, -0.0002], dtype=np.float64),
        }
        with TemporaryDirectory() as directory:
            output = Path(directory) / "dataset"
            with patch.object(
                bybit_funding_data,
                "fetch_symbol",
                return_value=arrays,
            ):
                result = bybit_funding_data.acquire(
                    output_root=output,
                    symbols=["BTCUSDT", "ETHUSDT"],
                    start_ms=0,
                    end_ms_exclusive=300,
                )
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["phase"], "DEVELOPMENT_OPEN")
            self.assertFalse(manifest["credentials_used"])
            self.assertFalse(manifest["sealed_holdout_acquired"])
            self.assertEqual(len(manifest["artifacts"]), 2)
            self.assertEqual(result["manifest_sha256"], bybit_funding_data._sha256(output / "manifest.json"))
            for row in manifest["artifacts"]:
                self.assertEqual(
                    row["sha256"], bybit_funding_data._sha256(output / row["relative_path"])
                )


if __name__ == "__main__":
    unittest.main()
