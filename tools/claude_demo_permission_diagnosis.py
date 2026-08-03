"""Why does the Demo interface show 4,996.30 USDT while the API returns canTrade=false?

The interface and the API disagree, which usually means one of four things, and they are
distinguishable by measurement rather than guesswork:

  WRONG HOST         Binance runs more than one non-production futures surface. The
                     classic testnet is `testnet.binancefuture.com`; `demo-fapi.binance.com`
                     is a different product. Credentials minted for one do not grant
                     trading on the other, and an account query against the wrong host can
                     return a real-looking balance with trading disabled.
  KEY PERMISSION     an API key without the futures permission yields canTrade=false even
                     when the account itself is funded and tradable in the browser.
  ACCOUNT STATE      the key or account can be locked or rate-restricted, which
                     /fapi/v1/apiTradingStatus reports separately from canTrade.
  ASSET / MODE       balance can sit in an asset or wallet the futures account cannot use,
                     so "available" in the interface is not margin available to trade.

Every probe is GET and read-only. No orders. Hosts are allowlisted here and the two
mainnet trading hosts are explicitly excluded, so a typo cannot reach production.
Credentials are read into memory, used for an HMAC, and never printed, logged or returned.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlencode

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from runtime.venue import _load_credentials, redacted_status  # noqa: E402

OUT = REPO / "artifacts" / "results" / "m03_demo_permission_diagnosis.json"

# Non-production hosts only. Mainnet is absent by construction and asserted below.
HOSTS = {
    "demo_fapi": "https://demo-fapi.binance.com",
    "futures_testnet": "https://testnet.binancefuture.com",
}
FORBIDDEN_HOSTS = ("fapi.binance.com", "api.binance.com", "dapi.binance.com")

PUBLIC_PROBES = ["/fapi/v1/time", "/fapi/v1/ping"]
SIGNED_PROBES = [
    "/fapi/v3/account", "/fapi/v2/account", "/fapi/v1/accountConfig",
    "/fapi/v3/balance", "/fapi/v2/balance",
    "/fapi/v1/apiTradingStatus", "/fapi/v1/multiAssetsMargin",
    "/fapi/v1/positionSide/dual", "/fapi/v1/commissionRate",
]
RECV_WINDOW = 5000
UA = {"User-Agent": "crypto-futures-autonomous-alpha/permission-diagnosis"}

# Only these fields are ever extracted, so a raw payload never lands in an artifact.
SAFE_FIELDS = (
    "canTrade", "canDeposit", "canWithdraw", "feeTier", "multiAssetsMargin",
    "totalWalletBalance", "availableBalance", "totalMarginBalance", "maxWithdrawAmount",
    "totalInitialMargin", "totalMaintMargin", "dualSidePosition", "tradeGroupId",
    "isLocked", "plannedRecoverTime", "updateTime",
)


def _assert_not_mainnet() -> None:
    """Exact hostname comparison, never substring.

    `fapi.binance.com` is a SUBSTRING of `demo-fapi.binance.com`, so a substring test
    rejects the legitimate non-production host. The same flaw runs the other way: a
    startswith test on a base URL would accept `demo-fapi.binance.com.evil.example`. Only
    parsing the netloc and comparing it exactly is correct in both directions.
    """
    from urllib.parse import urlsplit
    for base in HOSTS.values():
        host = urlsplit(base).hostname or ""
        if host in FORBIDDEN_HOSTS:
            raise SystemExit(f"refusing: {host} is a production host")


def probe(base: str, path: str, signed: bool, params: dict | None = None) -> dict:
    url = f"{base}{path}"
    items = list((params or {}).items())
    headers = dict(UA)
    if signed:
        key, secret = _load_credentials()
        # Server time from the same host, so a clock offset is not misread as a permission
        # problem -- that mistake would send this diagnosis down the wrong path entirely.
        try:
            req = urllib.request.Request(f"{base}/fapi/v1/time", headers=dict(UA))
            with urllib.request.urlopen(req, timeout=15) as fh:  # noqa: S310
                ts = int(json.loads(fh.read())["serverTime"])
        except Exception:
            return {"path": path, "ok": False, "error": "server time unavailable on this host"}
        items += [("recvWindow", str(RECV_WINDOW)), ("timestamp", str(ts))]
        query = urlencode(items)
        items.append(("signature", hmac.new(secret.encode(), query.encode(),
                                            hashlib.sha256).hexdigest()))
        headers["X-MBX-APIKEY"] = key
    query = urlencode(items)
    if query:
        url = f"{url}?{query}"
    try:
        req = urllib.request.Request(url, headers=headers, method="GET")
        with urllib.request.urlopen(req, timeout=20) as fh:  # noqa: S310
            payload = json.loads(fh.read())
    except urllib.error.HTTPError as exc:
        # The body can carry a Binance error code, which is exactly what distinguishes a
        # permission failure from a missing endpoint. It never contains the signature.
        try:
            body = json.loads(exc.read())
            code, msg = body.get("code"), body.get("msg")
        except Exception:
            code, msg = None, None
        return {"path": path, "ok": False, "http_status": exc.code,
                "binance_code": code, "binance_msg": msg}
    except Exception as exc:
        return {"path": path, "ok": False, "error": type(exc).__name__}

    out = {"path": path, "ok": True, "payload_kind": type(payload).__name__}
    if isinstance(payload, dict):
        out["fields"] = {k: payload[k] for k in SAFE_FIELDS if k in payload}
        if "assets" in payload and isinstance(payload["assets"], list):
            out["usdt_asset"] = next(
                ({k: a.get(k) for k in ("asset", "walletBalance", "availableBalance",
                                        "marginBalance", "maxWithdrawAmount")}
                 for a in payload["assets"] if a.get("asset") == "USDT"), None)
        if "positions" in payload and isinstance(payload["positions"], list):
            out["open_position_count"] = sum(
                1 for p in payload["positions"] if abs(float(p.get("positionAmt", 0) or 0)) > 0)
    elif isinstance(payload, list):
        out["list_length"] = len(payload)
        usdt = next((x for x in payload if isinstance(x, dict) and x.get("asset") == "USDT"), None)
        if usdt:
            out["usdt_entry"] = {k: usdt.get(k) for k in
                                 ("asset", "balance", "availableBalance", "crossWalletBalance")}
    return out


def main() -> None:
    _assert_not_mainnet()
    print("credentials:", json.dumps(redacted_status()))
    report = {"hosts": {}, "forbidden_hosts_excluded": list(FORBIDDEN_HOSTS)}

    for name, base in HOSTS.items():
        print(f"\n=== {name}  {base} ===")
        host_report = {"base": base, "public": {}, "signed": {}}
        for path in PUBLIC_PROBES:
            r = probe(base, path, signed=False)
            host_report["public"][path] = r
            print(f"  PUBLIC {path:34s} {'ok' if r['ok'] else r.get('http_status') or r.get('error')}")
        reachable = any(r["ok"] for r in host_report["public"].values())
        host_report["reachable"] = reachable
        if not reachable:
            print("  host unreachable; skipping signed probes")
            report["hosts"][name] = host_report
            continue
        for path in SIGNED_PROBES:
            params = {"symbol": "BTCUSDT"} if path == "/fapi/v1/commissionRate" else None
            r = probe(base, path, signed=True, params=params)
            host_report["signed"][path] = r
            if r["ok"]:
                detail = json.dumps(r.get("fields") or r.get("usdt_entry")
                                    or {"len": r.get("list_length")})
                print(f"  SIGNED {path:34s} ok   {detail[:150]}")
            else:
                print(f"  SIGNED {path:34s} FAIL http={r.get('http_status')} "
                      f"code={r.get('binance_code')} msg={r.get('binance_msg')}")
        report["hosts"][name] = host_report

    # ---- diagnosis -----------------------------------------------------------------
    findings = []
    tradable_host = None
    for name, h in report["hosts"].items():
        if not h.get("reachable"):
            findings.append(f"{name}: host not reachable from here")
            continue
        acct = h["signed"].get("/fapi/v3/account") or h["signed"].get("/fapi/v2/account") or {}
        if not acct.get("ok"):
            findings.append(
                f"{name}: account query FAILED (code {acct.get('binance_code')}, "
                f"{acct.get('binance_msg')}). If this is -2015 the key is not valid for this "
                f"host, which is the single most likely explanation for the interface/API "
                f"disagreement.")
            continue
        f = acct.get("fields", {})
        can = f.get("canTrade")
        bal = f.get("availableBalance") or (acct.get("usdt_asset") or {}).get("availableBalance")
        findings.append(f"{name}: canTrade={can}, availableBalance={bal}, feeTier={f.get('feeTier')}")
        if can:
            tradable_host = name
        status = h["signed"].get("/fapi/v1/apiTradingStatus", {})
        if status.get("ok"):
            findings.append(f"{name}: apiTradingStatus fields {json.dumps(status.get('fields'))}")

    report["findings"] = findings
    report["host_reporting_can_trade"] = tradable_host
    report["interpretation"] = (
        "if one host reports canTrade true and the other false, the credentials belong to that "
        "host and the runtime was querying the wrong surface -- a configuration error, fixable "
        "without any human decision. If BOTH report false while the interface shows a balance, "
        "the API key lacks the futures trading permission, which only the account owner can "
        "change in the Binance key settings, and that IS a genuine human gate."
    )
    report["orders_sent"] = 0
    report["mainnet_reached"] = False
    report["credentials"] = redacted_status()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True, default=str), encoding="utf-8")
    print("\n--- findings ---")
    for f in findings:
        print(" ", f)
    print(f"\nhost reporting canTrade=true: {tradable_host or 'NONE'}")
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
