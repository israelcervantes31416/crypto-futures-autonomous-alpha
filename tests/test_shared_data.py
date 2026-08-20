from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from alpha_engine.shared_data import (
    TradingDataRootError,
    downloaded_data_root,
    shared_download_path,
    trading_data_root,
)


class SharedDataPathTests(unittest.TestCase):
    def test_missing_environment_has_no_local_fallback(self) -> None:
        with patch.dict(os.environ, {}, clear=True), patch(
            "alpha_engine.shared_data._user_environment_value", return_value=""
        ):
            with self.assertRaisesRegex(TradingDataRootError, "no repo-local fallback"):
                trading_data_root()

    def test_relative_root_is_refused(self) -> None:
        with patch.dict(os.environ, {"TRADING_DATA_ROOT": "relative/data"}, clear=True):
            with self.assertRaisesRegex(TradingDataRootError, "absolute path"):
                trading_data_root(must_exist=False)

    def test_windows_user_environment_fallback_is_canonical(self) -> None:
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {}, clear=True), patch(
            "alpha_engine.shared_data._user_environment_value", return_value=folder
        ):
            self.assertEqual(trading_data_root(), Path(folder))

    def test_downloaded_namespace_and_safe_components(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "Downloaded").mkdir()
            with patch.dict(os.environ, {"TRADING_DATA_ROOT": str(root)}, clear=True):
                self.assertEqual(downloaded_data_root(), root / "Downloaded")
                self.assertEqual(
                    shared_download_path("Binance", "futures_um", "klines"),
                    root / "Downloaded" / "Binance" / "futures_um" / "klines",
                )
                with self.assertRaises(ValueError):
                    shared_download_path("..")
                with self.assertRaises(ValueError):
                    shared_download_path("Binance/futures_um")


if __name__ == "__main__":
    unittest.main()
