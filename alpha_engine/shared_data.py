"""Canonical resolution for reusable downloaded trading data.

Downloaded source data never falls back to a repository-local directory.  The caller must
provide ``TRADING_DATA_ROOT`` and the root must already exist.  Derived panels, features,
research artifacts and prospective ledgers remain project-local and do not use this module.
"""

from __future__ import annotations

import os
from pathlib import Path


ENV_NAME = "TRADING_DATA_ROOT"
DOWNLOADED_NAMESPACE = "Downloaded"


class TradingDataRootError(RuntimeError):
    """Raised when the canonical downloaded-data root cannot be resolved safely."""


def _user_environment_value() -> str:
    """Read the Windows user environment when a long-lived parent predates the variable."""
    if os.name != "nt":
        return ""
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _kind = winreg.QueryValueEx(key, ENV_NAME)
        return str(value).strip()
    except (FileNotFoundError, OSError):
        return ""


def trading_data_root(*, must_exist: bool = True) -> Path:
    """Return the absolute canonical trading-data root from the environment."""
    raw = os.environ.get(ENV_NAME, "").strip() or _user_environment_value()
    if not raw:
        raise TradingDataRootError(
            f"{ENV_NAME} is required; reusable market data has no repo-local fallback"
        )
    root = Path(raw).expanduser()
    if not root.is_absolute():
        raise TradingDataRootError(f"{ENV_NAME} must be an absolute path: {raw!r}")
    if must_exist and not root.is_dir():
        raise TradingDataRootError(f"{ENV_NAME} does not exist or is not a directory: {root}")
    return root


def downloaded_data_root(*, must_exist: bool = True) -> Path:
    """Return ``TRADING_DATA_ROOT/Downloaded`` without creating it implicitly."""
    root = trading_data_root(must_exist=must_exist) / DOWNLOADED_NAMESPACE
    if must_exist and not root.is_dir():
        raise TradingDataRootError(
            f"canonical downloaded-data namespace is absent: {root}; run the migration first"
        )
    return root


def shared_download_path(*parts: str, must_exist_root: bool = True) -> Path:
    """Resolve a safe path below the canonical downloaded-data namespace."""
    if not parts:
        return downloaded_data_root(must_exist=must_exist_root)
    for part in parts:
        candidate = Path(part)
        if not part or candidate.is_absolute() or part in {".", ".."} or len(candidate.parts) != 1:
            raise ValueError(f"unsafe downloaded-data path component: {part!r}")
    return downloaded_data_root(must_exist=must_exist_root).joinpath(*parts)


def binance_um_path(data_type: str, interval: str, representation: str) -> Path:
    return shared_download_path("Binance", "futures_um", data_type, interval, representation)


def binance_cm_liquidation_path() -> Path:
    return shared_download_path(
        "Binance", "futures_cm", "liquidationSnapshot", "event", "normalized_csv"
    )


def coinbase_spot_candles_path(interval: str) -> Path:
    return shared_download_path("Coinbase", "spot", "candles", interval, "normalized_npz")


def broad_forced_flow_paths() -> dict[str, Path]:
    """Source-oriented roots consumed together by the frozen G021B mechanics."""
    return {
        "liquidation": binance_cm_liquidation_path(),
        "metrics": binance_um_path("metrics", "5m", "normalized_csv"),
        "klines": binance_um_path("klines", "5m", "normalized_csv"),
        "funding": binance_um_path("fundingRate", "native", "normalized_csv"),
    }
