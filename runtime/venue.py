"""Binance Demo venue facts, read-only, plus the one gate that would send an order.

The backtest asserts costs and sizing rules that no venue ever confirmed. It charges
5.5 bp taker when the Demo preflight recorded 4 bp at tier 0, and it sizes positions
in continuous quantity with no lot step, no price tick and no minimum notional. Those
filters are exactly where a $100k book split into eight legs of a few thousand dollars
each could quantise badly, and nobody has measured it. This module fetches the real
filters so the divergence can be priced instead of assumed.

Everything here is GET. `submit_order` exists so the gate is explicit and testable,
and it raises unconditionally while `ORDER_SUBMISSION_ENABLED` is False.

Secrets discipline: the key and secret are read into memory from the authorised
external file, used to compute an HMAC, and never returned, printed, logged, stored,
placed in an exception message or written to any artifact. `redacted_status` is the
only thing this module will say about them.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode, urlsplit

from . import ORDER_SUBMISSION_ENABLED

REPO = Path(__file__).resolve().parents[1]

# The credential file lives outside the repository by contract, so where it lives is a
# machine fact and must not be a committed one. It resolves from CRYPTO_FUTURES_DEMO_ENV
# first, then from TRADING_SECRETS_ROOT, and finally from a per-user default under the
# home directory. An absent file is not a crash: `_load_credentials` raises
# `VenueUnavailable` and every signed call refuses cleanly, which is the same behaviour
# the hard-coded path produced on any machine that was not the author's.
DEMO_ENV_VARIABLE = "CRYPTO_FUTURES_DEMO_ENV"
SECRETS_ROOT_VARIABLE = "TRADING_SECRETS_ROOT"
DEMO_ENV_FILENAME = "binance-demo.env"


def secrets_path() -> Path:
    """Resolve the authorised Demo credential file without hard-coding a machine path."""
    configured = os.environ.get(DEMO_ENV_VARIABLE, "").strip()
    if configured:
        return Path(configured).expanduser()
    root = os.environ.get(SECRETS_ROOT_VARIABLE, "").strip()
    if root:
        return Path(root).expanduser() / DEMO_ENV_FILENAME
    return Path.home() / ".crypto-futures" / DEMO_ENV_FILENAME

DEMO_FAPI_BASE = "https://demo-fapi.binance.com"
ALLOWED_BASES = frozenset({DEMO_FAPI_BASE})
ALLOWED_HOSTS = frozenset({urlsplit(DEMO_FAPI_BASE).hostname})
MAINNET_HOSTS = frozenset({"fapi.binance.com", "api.binance.com", "dapi.binance.com"})
RECV_WINDOW_MS = 5_000
UA = {"User-Agent": "crypto-futures-autonomous-alpha/runtime"}

# Every path the runtime may reach, all GET. Anything not listed is refused by the
# client itself rather than by the caller remembering not to ask.
PUBLIC_PATHS = frozenset({"/fapi/v1/time", "/fapi/v1/exchangeInfo", "/fapi/v1/premiumIndex"})
SIGNED_PATHS = frozenset({"/fapi/v3/account", "/fapi/v2/account", "/fapi/v3/positionRisk",
                          "/fapi/v1/commissionRate", "/fapi/v1/accountConfig"})


class OrderSubmissionDisabled(RuntimeError):
    pass


class VenueUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class SymbolFilters:
    """The venue's real quantisation for one symbol."""

    symbol: str
    tick_size: float
    step_size: float
    min_qty: float
    min_notional: float
    # The venue's own listing date. Captured because the frozen universe rule turned out to
    # carry a ~90-day listing-age requirement, and reconstructing that requirement from the
    # panel alone is impossible on a short forward window: counting printed days inside a
    # 32-day panel can never reach 90, so a naive port empties the universe. True listing age
    # comes from here. Zero means the venue did not report it.
    onboard_date_ms: int = 0

    def quantise(self, qty: float, price: float) -> tuple[float, str | None]:
        """Round a target quantity to what the venue would actually accept."""
        if self.step_size > 0:
            steps = int(abs(qty) / self.step_size)
            out = steps * self.step_size * (1.0 if qty >= 0 else -1.0)
        else:
            out = qty
        if abs(out) < self.min_qty:
            return 0.0, "below_min_qty"
        if abs(out) * price < self.min_notional:
            return 0.0, "below_min_notional"
        return out, None


def _load_credentials() -> tuple[str, str]:
    """Read the two values into memory. Never returned to a caller that logs."""
    secrets = secrets_path()
    if not secrets.exists():
        raise VenueUnavailable("authorised Demo credential file is not present")
    parsed: dict[str, str] = {}
    for raw in secrets.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        if name not in {"BINANCE_DEMO_API_KEY", "BINANCE_DEMO_API_SECRET"}:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        parsed[name] = value
    if not parsed.get("BINANCE_DEMO_API_KEY") or not parsed.get("BINANCE_DEMO_API_SECRET"):
        raise VenueUnavailable("Demo credential file is missing a required variable")
    return parsed["BINANCE_DEMO_API_KEY"], parsed["BINANCE_DEMO_API_SECRET"]


def redacted_status() -> dict:
    try:
        _load_credentials()
    except VenueUnavailable as exc:
        return {"credentials": "UNAVAILABLE", "detail": str(exc), "values_exposed": "none"}
    return {"credentials": "LOADED_IN_MEMORY_ONLY", "environment": "BINANCE_DEMO_TESTNET_ONLY",
            "values_exposed": "none", "mainnet_reached": False, "orders_sent": 0}


class DemoReadOnlyClient:
    def __init__(self, timeout: float = 15.0) -> None:
        self._timeout = timeout

    def _get(self, path: str, params: dict | None = None, signed: bool = False):
        if path not in (SIGNED_PATHS if signed else PUBLIC_PATHS):
            raise VenueUnavailable(f"path {path} is not on the runtime allowlist")
        items = list((params or {}).items())
        headers = dict(UA)
        if signed:
            key, secret = _load_credentials()
            items += [("recvWindow", str(RECV_WINDOW_MS)),
                      ("timestamp", str(self.server_time_ms()))]
            query = urlencode(items)
            items.append(("signature", hmac.new(secret.encode(), query.encode(),
                                                hashlib.sha256).hexdigest()))
            headers["X-MBX-APIKEY"] = key
        query = urlencode(items)
        url = f"{DEMO_FAPI_BASE}{path}" + (f"?{query}" if query else "")
        # Exact hostname comparison. A startswith test on the base URL would accept
        # `demo-fapi.binance.com.evil.example`, and a substring test for mainnet would
        # reject the legitimate host because `fapi.binance.com` is a substring of
        # `demo-fapi.binance.com`. Only the parsed netloc is safe in both directions.
        if urlsplit(url).hostname not in ALLOWED_HOSTS:
            raise VenueUnavailable("host is not allowlisted")
        try:
            req = urllib.request.Request(url, headers=headers, method="GET")
            with urllib.request.urlopen(req, timeout=self._timeout) as fh:  # noqa: S310
                return json.loads(fh.read())
        except urllib.error.HTTPError as exc:
            # The body can echo the query string, which contains the signature. Never
            # propagate it; the status code is what a caller legitimately needs.
            raise VenueUnavailable(f"{path} returned HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            raise VenueUnavailable(f"{path} unreachable or unparseable") from None

    def server_time_ms(self) -> int:
        req = urllib.request.Request(f"{DEMO_FAPI_BASE}/fapi/v1/time", headers=dict(UA))
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as fh:  # noqa: S310
                return int(json.loads(fh.read())["serverTime"])
        except Exception:
            raise VenueUnavailable("/fapi/v1/time unreachable") from None

    def filters(self, symbols: list[str]) -> dict[str, SymbolFilters]:
        info = self._get("/fapi/v1/exchangeInfo")
        want = set(symbols)
        out: dict[str, SymbolFilters] = {}
        for s in info.get("symbols", []):
            if s.get("symbol") not in want:
                continue
            f = {x["filterType"]: x for x in s.get("filters", [])}
            out[s["symbol"]] = SymbolFilters(
                symbol=s["symbol"],
                tick_size=float(f.get("PRICE_FILTER", {}).get("tickSize", 0.0) or 0.0),
                step_size=float(f.get("LOT_SIZE", {}).get("stepSize", 0.0) or 0.0),
                min_qty=float(f.get("LOT_SIZE", {}).get("minQty", 0.0) or 0.0),
                min_notional=float(f.get("MIN_NOTIONAL", {}).get("notional", 0.0) or 0.0),
                onboard_date_ms=int(s.get("onboardDate", 0) or 0),
            )
        return out

    def commission(self, symbol: str) -> dict:
        r = self._get("/fapi/v1/commissionRate", {"symbol": symbol}, signed=True)
        return {"symbol": symbol,
                "maker_bps": float(r["makerCommissionRate"]) * 1e4,
                "taker_bps": float(r["takerCommissionRate"]) * 1e4}

    def account_summary(self) -> dict:
        """Only aggregates. No addresses, no identifiers, no raw payload.

        `canTrade` comes from /fapi/v1/accountConfig, NOT from /fapi/v3/account. The v3
        account response omits the field entirely, so reading it there with a False default
        reported canTrade=false for a fully tradable account -- which is exactly the bug
        that produced the reported contradiction with the Demo interface. Balances still
        come from v3; only the permission flags moved.
        """
        r = self._get("/fapi/v3/account", signed=True)
        summary = {"total_wallet_balance": float(r.get("totalWalletBalance", 0.0)),
                   "available_balance": float(r.get("availableBalance", 0.0)),
                   "total_maintenance_margin": float(r.get("totalMaintMargin", 0.0))}
        try:
            cfg = self._get("/fapi/v1/accountConfig", signed=True)
        except VenueUnavailable:
            cfg = {}
        summary.update({
            "can_trade": bool(cfg.get("canTrade", False)),
            "fee_tier": cfg.get("feeTier"),
            "multi_assets_margin": cfg.get("multiAssetsMargin"),
            "dual_side_position": cfg.get("dualSidePosition"),
            "permission_source": "/fapi/v1/accountConfig",
            "note": "canTrade being true is a venue capability flag and is NOT an "
                    "authorisation to send orders",
        })
        return summary

    def open_positions(self) -> dict[str, float]:
        rows = self._get("/fapi/v3/positionRisk", signed=True)
        return {r["symbol"]: float(r["positionAmt"]) for r in rows
                if abs(float(r.get("positionAmt", 0.0))) > 0}

    def submit_order(self, *_args, **_kwargs):
        """The gate. Present so it is explicit and testable; never open here."""
        raise OrderSubmissionDisabled(
            "ORDER_SUBMISSION_ENABLED is False. Every intent is produced, priced, logged "
            "and reconciled; nothing is sent. Opening this gate is a human decision."
        )


def gate_status() -> dict:
    return {"order_submission_enabled": ORDER_SUBMISSION_ENABLED,
            "allowed_bases": sorted(ALLOWED_BASES),
            "allowed_public_paths": sorted(PUBLIC_PATHS),
            "allowed_signed_paths": sorted(SIGNED_PATHS),
            "methods": ["GET"],
            "mainnet": "NOT_REACHABLE_BY_CONSTRUCTION",
            "real_capital": "NONE"}
