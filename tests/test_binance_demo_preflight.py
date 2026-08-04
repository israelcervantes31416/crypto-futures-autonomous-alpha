from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import urlparse

from alpha_engine.binance_demo_preflight import (
    BinanceDemoReadOnlyClient,
    DemoCredentials,
    ENDPOINTS,
    Endpoint,
    load_demo_credentials,
    summarize_response,
)


class BinanceDemoPreflightTests(unittest.TestCase):
    def test_credentials_are_loaded_without_repr_disclosure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "demo.env"
            path.write_text(
                "BINANCE_DEMO_API_KEY=visible-only-to-test\n"
                "BINANCE_DEMO_API_SECRET='also-test-only'\n"
                "DEMO_ORDER_CONFIRMATION=ignored\n",
                encoding="utf-8",
            )
            credentials = load_demo_credentials(path)
        self.assertEqual(credentials.api_key, "visible-only-to-test")
        self.assertEqual(credentials.api_secret, "also-test-only")
        self.assertNotIn(credentials.api_key, repr(credentials))
        self.assertNotIn(credentials.api_secret, repr(credentials))

    def test_non_allowlisted_endpoint_is_rejected_before_transport(self) -> None:
        called = False

        def transport(_request, _timeout):
            nonlocal called
            called = True
            return 200, b"{}"

        client = BinanceDemoReadOnlyClient(
            DemoCredentials("key", "secret"), transport=transport
        )
        with self.assertRaisesRegex(ValueError, "endpoint"):
            client._request(
                Endpoint("order", "https://demo-fapi.binance.com", "/fapi/v1/order"),
                1,
            )
        self.assertFalse(called)

    def test_signed_requests_are_get_only_and_results_do_not_contain_secrets(self) -> None:
        captured: list[tuple[str, str, str | None]] = []

        def transport(request, _timeout):
            captured.append(
                (request.get_method(), request.full_url, request.get_header("X-mbx-apikey"))
            )
            return 200, b"{}"

        credentials = DemoCredentials("private-key", "private-secret")
        client = BinanceDemoReadOnlyClient(credentials, transport=transport)
        result = client._request(ENDPOINTS[0], 1_700_000_000_000)
        rendered = json.dumps(result)
        self.assertEqual(captured[0][0], "GET")
        self.assertEqual(captured[0][2], "private-key")
        self.assertEqual(urlparse(captured[0][1]).hostname, "demo-fapi.binance.com")
        self.assertNotIn("private-key", rendered)
        self.assertNotIn("private-secret", rendered)
        self.assertNotIn("signature", rendered)

    def test_papi_ok_catchall_is_not_semantic_json(self) -> None:
        endpoint = next(item for item in ENDPOINTS if item.name == "portfolio_account")
        result = summarize_response(endpoint, 200, b"ok")
        self.assertFalse(result["semantic_json"])
        self.assertEqual(result["body_sentinel"], "OK")

    def test_binance_error_message_is_categorized_not_serialized(self) -> None:
        endpoint = ENDPOINTS[0]
        body = b'{"code":-2015,"msg":"Invalid API-key, IP, or permissions."}'
        result = summarize_response(endpoint, 401, body)
        self.assertEqual(result["error_category"], "API_KEY_OR_PERMISSION_REJECTED")
        self.assertNotIn("msg", result)


if __name__ == "__main__":
    unittest.main()
