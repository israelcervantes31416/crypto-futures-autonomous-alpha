"""Secret-safe, GET-only Binance Demo account preflight.

The module deliberately supports only the two Binance Demo hosts and a small
allowlist of read-only endpoints.  It never serializes credentials, signatures,
signed URLs, raw account payloads, balances, or positions.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import hashlib
import hmac
import json
from pathlib import Path
import time
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


DEMO_FAPI_BASE = "https://demo-fapi.binance.com"
DEMO_API_BASE = "https://demo-api.binance.com"
ALLOWED_BASES = frozenset({DEMO_FAPI_BASE, DEMO_API_BASE})
RECV_WINDOW_MS = 5_000


@dataclass(frozen=True)
class DemoCredentials:
    api_key: str = field(repr=False)
    api_secret: str = field(repr=False)


@dataclass(frozen=True)
class Endpoint:
    name: str
    base_url: str
    path: str
    params: tuple[tuple[str, str], ...] = ()
    signed: bool = True
    family: str = "usdm"


ENDPOINTS = (
    Endpoint("usdm_account_v3", DEMO_FAPI_BASE, "/fapi/v3/account"),
    Endpoint("usdm_account_config", DEMO_FAPI_BASE, "/fapi/v1/accountConfig"),
    Endpoint("usdm_multi_assets_mode", DEMO_FAPI_BASE, "/fapi/v1/multiAssetsMargin"),
    Endpoint(
        "usdm_btc_commission",
        DEMO_FAPI_BASE,
        "/fapi/v1/commissionRate",
        (("symbol", "BTCUSDT"),),
    ),
    Endpoint("portfolio_account", DEMO_FAPI_BASE, "/papi/v1/account", family="portfolio"),
    Endpoint("portfolio_balance", DEMO_FAPI_BASE, "/papi/v1/balance", family="portfolio"),
    Endpoint(
        "portfolio_um_account_config",
        DEMO_FAPI_BASE,
        "/papi/v1/um/accountConfig",
        family="portfolio",
    ),
    Endpoint(
        "portfolio_um_btc_commission",
        DEMO_FAPI_BASE,
        "/papi/v1/um/commissionRate",
        (("symbol", "BTCUSDT"),),
        family="portfolio",
    ),
    Endpoint(
        "portfolio_negative_control",
        DEMO_FAPI_BASE,
        "/papi/v1/codex-read-only-capability-control",
        family="control",
    ),
    Endpoint(
        "portfolio_collateral_rate",
        DEMO_API_BASE,
        "/sapi/v1/portfolio/collateralRate",
        family="collateral",
    ),
)


def load_demo_credentials(path: Path) -> DemoCredentials:
    """Load only the two required secrets without mutating the environment."""

    parsed: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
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

    missing = [
        name
        for name in ("BINANCE_DEMO_API_KEY", "BINANCE_DEMO_API_SECRET")
        if not parsed.get(name)
    ]
    if missing:
        raise ValueError("missing required Binance Demo credential variables")
    return DemoCredentials(
        api_key=parsed["BINANCE_DEMO_API_KEY"],
        api_secret=parsed["BINANCE_DEMO_API_SECRET"],
    )


def _error_category(code: int | None, message: str) -> str:
    lowered = message.lower()
    if code in {-1021} or "timestamp" in lowered:
        return "TIMESTAMP_REJECTED"
    if code in {-1022} or "signature" in lowered:
        return "SIGNATURE_REJECTED"
    if code in {-2014, -2015} or "api-key" in lowered or "api key" in lowered:
        return "API_KEY_OR_PERMISSION_REJECTED"
    if "not found" in lowered or code in {-1002, -404}:
        return "ENDPOINT_OR_AUTHORIZATION_UNAVAILABLE"
    return "BINANCE_ERROR"


def _json_shape(payload: Any) -> dict[str, object]:
    if isinstance(payload, dict):
        return {
            "payload_kind": "object",
            "top_level_fields": sorted(str(key) for key in payload),
        }
    if isinstance(payload, list):
        first_fields: list[str] = []
        if payload and isinstance(payload[0], dict):
            first_fields = sorted(str(key) for key in payload[0])
        return {
            "payload_kind": "array",
            "item_count": len(payload),
            "first_item_fields": first_fields,
        }
    return {"payload_kind": type(payload).__name__}


def _summarize_success(endpoint: Endpoint, payload: Any) -> dict[str, object]:
    summary = _json_shape(payload)
    summary["semantic_json"] = isinstance(payload, (dict, list))
    if not isinstance(payload, dict):
        return summary

    if endpoint.name == "usdm_account_v3":
        assets = payload.get("assets")
        positions = payload.get("positions")
        summary.update(
            {
                "fee_tier": payload.get("feeTier"),
                "can_trade": payload.get("canTrade"),
                "multi_assets_margin": payload.get("multiAssetsMargin"),
                "asset_count": len(assets) if isinstance(assets, list) else None,
                "position_count": len(positions) if isinstance(positions, list) else None,
            }
        )
    elif endpoint.name in {"usdm_account_config", "portfolio_um_account_config"}:
        for source, target in (
            ("feeTier", "fee_tier"),
            ("canTrade", "can_trade"),
            ("dualSidePosition", "dual_side_position"),
            ("multiAssetsMargin", "multi_assets_margin"),
            ("tradeGroupId", "trade_group_id"),
        ):
            if source in payload:
                summary[target] = payload[source]
    elif endpoint.name == "usdm_multi_assets_mode":
        summary["multi_assets_margin"] = payload.get("multiAssetsMargin")
    elif endpoint.name in {"usdm_btc_commission", "portfolio_um_btc_commission"}:
        summary["symbol"] = payload.get("symbol")
        summary["maker_commission_rate"] = payload.get("makerCommissionRate")
        summary["taker_commission_rate"] = payload.get("takerCommissionRate")
    elif endpoint.name == "portfolio_account":
        summary.update(
            {
                "portfolio_margin_fields_present": sorted(
                    field
                    for field in (
                        "uniMMR",
                        "accountEquity",
                        "actualEquity",
                        "accountMaintMargin",
                    )
                    if field in payload
                )
            }
        )
    return summary


def summarize_response(endpoint: Endpoint, status: int, body: bytes) -> dict[str, object]:
    base: dict[str, object] = {
        "name": endpoint.name,
        "family": endpoint.family,
        "base_url": endpoint.base_url,
        "path": endpoint.path,
        "method": "GET",
        "http_status": status,
    }
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        token = body.decode("utf-8", errors="replace").strip().lower()
        base.update(
            {
                "payload_kind": "non_json",
                "semantic_json": False,
                "body_sentinel": "OK" if token == "ok" else "REDACTED_NON_JSON",
                "body_bytes": len(body),
            }
        )
        return base

    if isinstance(payload, dict) and isinstance(payload.get("code"), int) and payload["code"] < 0:
        message = str(payload.get("msg", ""))
        base.update(
            {
                "payload_kind": "binance_error",
                "semantic_json": False,
                "binance_code": payload["code"],
                "error_category": _error_category(payload["code"], message),
            }
        )
        return base
    base.update(_summarize_success(endpoint, payload))
    return base


Transport = Callable[[Request, float], tuple[int, bytes]]


def _default_transport(request: Request, timeout: float) -> tuple[int, bytes]:
    try:
        with urlopen(request, timeout=timeout) as response:  # noqa: S310 - host allowlisted
            return int(response.status), response.read()
    except HTTPError as exc:
        return int(exc.code), exc.read()
    except URLError:
        return 0, b""


class BinanceDemoReadOnlyClient:
    def __init__(
        self,
        credentials: DemoCredentials,
        *,
        timeout: float = 10.0,
        transport: Transport = _default_transport,
    ) -> None:
        self._credentials = credentials
        self._timeout = timeout
        self._transport = transport

    def _request(self, endpoint: Endpoint, timestamp_ms: int) -> dict[str, object]:
        if endpoint.base_url not in ALLOWED_BASES:
            raise ValueError("Binance host is not allowlisted")
        if endpoint not in ENDPOINTS:
            raise ValueError("endpoint is not allowlisted")
        params = list(endpoint.params)
        headers = {"User-Agent": "crypto-futures-autonomous-alpha/demo-preflight"}
        if endpoint.signed:
            params.extend(
                (("recvWindow", str(RECV_WINDOW_MS)), ("timestamp", str(timestamp_ms)))
            )
            query = urlencode(params)
            signature = hmac.new(
                self._credentials.api_secret.encode("utf-8"),
                query.encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            params.append(("signature", signature))
            headers["X-MBX-APIKEY"] = self._credentials.api_key
        query = urlencode(params)
        suffix = f"?{query}" if query else ""
        request = Request(
            f"{endpoint.base_url}{endpoint.path}{suffix}",
            headers=headers,
            method="GET",
        )
        status, body = self._transport(request, self._timeout)
        if status == 0:
            return {
                "name": endpoint.name,
                "family": endpoint.family,
                "base_url": endpoint.base_url,
                "path": endpoint.path,
                "method": "GET",
                "http_status": 0,
                "payload_kind": "transport_error",
                "semantic_json": False,
                "error_category": "NETWORK_UNAVAILABLE",
            }
        return summarize_response(endpoint, status, body)

    def server_time_ms(self) -> tuple[int, dict[str, object]]:
        endpoint = Endpoint(
            "usdm_server_time",
            DEMO_FAPI_BASE,
            "/fapi/v1/time",
            signed=False,
            family="public",
        )
        request = Request(
            f"{endpoint.base_url}{endpoint.path}",
            headers={"User-Agent": "crypto-futures-autonomous-alpha/demo-preflight"},
            method="GET",
        )
        status, body = self._transport(request, self._timeout)
        try:
            payload = json.loads(body.decode("utf-8"))
            server_time = int(payload["serverTime"])
        except (KeyError, TypeError, ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("Binance Demo server time unavailable") from exc
        return server_time, {
            "name": endpoint.name,
            "base_url": endpoint.base_url,
            "path": endpoint.path,
            "method": "GET",
            "http_status": status,
            "semantic_json": True,
        }

    def run(self) -> dict[str, object]:
        local_before = int(time.time() * 1000)
        server_time, public_time = self.server_time_ms()
        local_after = int(time.time() * 1000)
        midpoint = (local_before + local_after) // 2
        observations = [self._request(endpoint, server_time) for endpoint in ENDPOINTS]
        by_name = {str(item["name"]): item for item in observations}

        usdm_names = (
            "usdm_account_v3",
            "usdm_account_config",
            "usdm_multi_assets_mode",
            "usdm_btc_commission",
        )
        portfolio_names = (
            "portfolio_account",
            "portfolio_balance",
            "portfolio_um_account_config",
            "portfolio_um_btc_commission",
        )
        usdm_ok = all(bool(by_name[name].get("semantic_json")) for name in usdm_names)
        portfolio_ok = all(
            bool(by_name[name].get("semantic_json")) for name in portfolio_names
        )
        control = by_name["portfolio_negative_control"]
        portfolio_control_collision = (
            not bool(control.get("semantic_json"))
            and control.get("body_sentinel") == "OK"
            and all(by_name[name].get("body_sentinel") == "OK" for name in portfolio_names)
        )
        collateral_ok = bool(by_name["portfolio_collateral_rate"].get("semantic_json"))

        if portfolio_ok and not portfolio_control_collision:
            portfolio_status = "DEMO_PORTFOLIO_MARGIN_SEMANTIC_ENDPOINTS_AVAILABLE"
        elif portfolio_control_collision:
            portfolio_status = "DEMO_FAPI_PAPI_CATCHALL_ONLY_NOT_SEMANTICALLY_AVAILABLE"
        else:
            portfolio_status = "DEMO_PORTFOLIO_MARGIN_NOT_AVAILABLE"

        return {
            "schema_version": "1.0",
            "phase": "DEVELOPMENT_BINANCE_DEMO_READ_ONLY_PREFLIGHT",
            "safety_contract": {
                "environment": "BINANCE_DEMO_TESTNET_ONLY",
                "http_methods": ["GET"],
                "credential_values_serialized": False,
                "signatures_serialized": False,
                "raw_payloads_serialized": False,
                "orders_or_state_changes": 0,
                "persistent_processes": 0,
                "production_endpoints": 0,
            },
            "public_time": public_time,
            "clock_offset_ms": server_time - midpoint,
            "observations": observations,
            "capabilities": {
                "demo_usdm_signed_user_data": usdm_ok,
                "demo_portfolio_margin_semantic_user_data": portfolio_ok
                and not portfolio_control_collision,
                "demo_portfolio_collateral_schedule": collateral_ok,
                "portfolio_margin_status": portfolio_status,
            },
            "transferability": {
                "authentication_signing_and_parser": "TRANSFERABLE_IF_USDM_SIGNED_USER_DATA_TRUE",
                "portfolio_margin_eligibility_and_netting": "NOT_TRANSFERABLE_FROM_DEMO",
                "production_fee_tier": "NOT_TRANSFERABLE_FROM_DEMO",
                "production_collateral_haircuts_and_tiers": "NOT_TRANSFERABLE_FROM_DEMO",
                "production_account_equity_and_maintenance": "NOT_TRANSFERABLE_FROM_DEMO",
            },
            "sealed_data": {
                "test": "SEALED_UNOPENED",
                "confirmation": "SEALED_UNOPENED",
            },
            "independent_cross_agent_reproduction": "PENDING",
        }


def run(credentials_path: Path, output: Path | None) -> dict[str, object]:
    credentials = load_demo_credentials(credentials_path)
    result = BinanceDemoReadOnlyClient(credentials).run()
    rendered = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if credentials.api_key in rendered or credentials.api_secret in rendered:
        raise RuntimeError("credential serialization guard failed")
    if output:
        if output.exists():
            raise FileExistsError(f"Demo preflight result exists: {output}")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8", newline="\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--credentials", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.credentials, args.output)
    print(
        json.dumps(
            {
                "phase": result["phase"],
                "capabilities": result["capabilities"],
                "safety_contract": result["safety_contract"],
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
