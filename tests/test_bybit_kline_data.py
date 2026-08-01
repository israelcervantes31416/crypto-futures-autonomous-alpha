from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from alpha_engine import bybit_kline_data


class BybitKlineDataTests(unittest.TestCase):
    def test_fetch_symbol_paginates_backwards_and_sorts(self) -> None:
        def fake_request(params: dict[str, str | int]) -> dict[str, object]:
            cursor = int(params["end"])
            timestamps = [400, 300] if cursor >= 400 else [200, 100]
            return {
                "retCode": 0,
                "result": {
                    "category": "spot",
                    "symbol": "BTCUSDT",
                    "list": [[str(ts), "1", "2", "0.5", "1.5", "10", "15"] for ts in timestamps],
                },
            }

        with (
            patch.object(bybit_kline_data, "_request", side_effect=fake_request),
            patch.object(bybit_kline_data, "REQUEST_DELAY_SECONDS", 0.0),
        ):
            result = bybit_kline_data.fetch_symbol("spot", "BTCUSDT", 100, 501)
        np.testing.assert_array_equal(result["open_time_ms"], [100, 200, 300, 400])
        np.testing.assert_allclose(result["open"], 1.0)

    def test_acquire_writes_manifest_and_twice_symbol_artifacts(self) -> None:
        arrays = {
            "open_time_ms": np.asarray([100, 200], dtype=np.int64),
            "open": np.asarray([1.0, 1.1]),
            "high": np.asarray([1.2, 1.3]),
            "low": np.asarray([0.9, 1.0]),
            "close": np.asarray([1.1, 1.2]),
            "volume": np.asarray([10.0, 11.0]),
            "turnover": np.asarray([11.0, 13.2]),
        }
        with TemporaryDirectory() as directory:
            output = Path(directory) / "dataset"
            with patch.object(bybit_kline_data, "fetch_symbol", return_value=arrays):
                result = bybit_kline_data.acquire(
                    output_root=output,
                    symbols=["BTCUSDT", "ETHUSDT"],
                    start_ms=0,
                    end_ms_exclusive=300,
                )
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["artifacts"]), 4)
            self.assertFalse(manifest["credentials_used"])
            self.assertFalse(manifest["sealed_holdout_acquired"])
            self.assertEqual(result["manifest_sha256"], bybit_kline_data._sha256(output / "manifest.json"))


if __name__ == "__main__":
    unittest.main()
