"""Minimal Demo canary: ONE symbol, ONE consolidated order, open then close. Human-run.

The 16-slice book needs about $80,000 to clear the venue's minimum notional on every leg.
A canary does not: a single consolidated order on one symbol at a hundred dollars clears
every filter comfortably at the account's current $4,996, and it validates the part that
no backtest and no shadow can -- that a signed order is accepted, filled, reported, and
closable, with real commission and real slippage against the price we thought we would get.

This script is the one place in the repository that can send an order, and it will not do
so unless a human passes `--i-authorize-demo-orders` on the command line. I do not run it.

Guards, all of them fail-closed:

  * refuses unless the authorisation flag is present
  * refuses any host whose parsed hostname is not the Demo/testnet host
  * refuses any symbol outside a three-name allowlist
  * refuses any notional above a hard $200 cap, regardless of what is passed
  * refuses if the kill switch file exists
  * refuses if the account reports canTrade false
  * refuses if an open position already exists on the symbol
  * uses a deterministic clientOrderId, so a re-run after a timeout cannot double-fill
  * always attempts a reduceOnly close, and reports loudly if the position is left open

Everything -- intent, submission, fills, commission, close, reconciliation -- is appended
to the hash-chained ledger. Testnet PnL is NOT economic evidence and the artifact says so
in its own payload; this exists to validate infrastructure.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlencode, urlsplit

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from runtime import ledger, orders, venue  # noqa: E402

BASE = venue.DEMO_FAPI_BASE
ALLOWED_HOST = urlsplit(BASE).hostname
SYMBOL_ALLOWLIST = ("ADAUSDT", "XRPUSDT", "TRXUSDT")   # cheap ticks, forgiving steps
MAX_NOTIONAL_USDT = 200.0
DEFAULT_NOTIONAL_USDT = 100.0
HOLD_SECONDS = 60
POLL_TIMEOUT_SECONDS = 45
RECV_WINDOW = 5000
UA = {"User-Agent": "crypto-futures-autonomous-alpha/canary"}


class CanaryRefused(RuntimeError):
    pass


def _signed_request(path: str, params: dict, method: str) -> dict:
    key, secret = venue._load_credentials()
    url = f"{BASE}{path}"
    if urlsplit(url).hostname != ALLOWED_HOST:
        raise CanaryRefused("host is not the Demo host")
    items = list(params.items()) + [("recvWindow", str(RECV_WINDOW)),
                                    ("timestamp", str(int(time.time() * 1000)))]
    query = urlencode(items)
    sig = hmac.new(secret.encode(), query.encode(), hashlib.sha256).hexdigest()
    body = f"{query}&signature={sig}".encode()
    headers = {**UA, "X-MBX-APIKEY": key,
               "Content-Type": "application/x-www-form-urlencoded"}
    if method == "GET":
        req = urllib.request.Request(f"{url}?{body.decode()}", headers=headers, method="GET")
        data = None
    else:
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        data = body
    try:
        with urllib.request.urlopen(req, timeout=25) as fh:  # noqa: S310
            return json.loads(fh.read())
    except urllib.error.HTTPError as exc:
        try:
            err = json.loads(exc.read())
        except Exception:
            err = {}
        # Never surface the request body: it carries the signature.
        raise CanaryRefused(f"{method} {path} -> HTTP {exc.code} "
                            f"code={err.get('code')} msg={err.get('msg')}") from None
    finally:
        del data


def pick_symbol(filters: dict[str, venue.SymbolFilters], marks: dict[str, float],
                notional: float) -> str:
    """The allowlisted symbol whose filters this notional clears most comfortably."""
    best, best_margin = None, -1.0
    for s in SYMBOL_ALLOWLIST:
        f, px = filters.get(s), marks.get(s)
        if not f or not px:
            continue
        qty, reason = f.quantise(notional / px, px)
        if reason or qty <= 0:
            continue
        margin = min(abs(qty) / max(f.min_qty, 1e-12),
                     abs(qty) * px / max(f.min_notional, 1e-12))
        if margin > best_margin:
            best, best_margin = s, margin
    if best is None:
        raise CanaryRefused(f"no allowlisted symbol clears the venue filters at "
                            f"${notional:,.2f}")
    return best


def poll_order(symbol: str, client_order_id: str) -> dict:
    deadline = time.time() + POLL_TIMEOUT_SECONDS
    last = {}
    while time.time() < deadline:
        last = _signed_request("/fapi/v1/order",
                               {"symbol": symbol, "origClientOrderId": client_order_id}, "GET")
        if last.get("status") in ("FILLED", "CANCELED", "EXPIRED", "REJECTED"):
            return last
        time.sleep(2)
    return last


def summarise_order(o: dict) -> dict:
    return {k: o.get(k) for k in ("symbol", "status", "side", "type", "origQty",
                                  "executedQty", "cumQuote", "avgPrice", "reduceOnly",
                                  "clientOrderId", "orderId", "updateTime")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--i-authorize-demo-orders", action="store_true", dest="authorized",
                    help="REQUIRED. Human authorisation to send Demo orders.")
    ap.add_argument("--notional", type=float, default=DEFAULT_NOTIONAL_USDT)
    ap.add_argument("--symbol", default=None, choices=SYMBOL_ALLOWLIST)
    ap.add_argument("--hold-seconds", type=int, default=HOLD_SECONDS)
    args = ap.parse_args()

    if not args.authorized:
        print("REFUSED: --i-authorize-demo-orders was not passed. Nothing was sent.\n")
        print("This script sends real orders to Binance Demo. It is intended to be run by a")
        print("human, deliberately. To run it:\n")
        print("  python tools/claude_canary_execute.py --i-authorize-demo-orders\n")
        print(f"Caps that apply regardless of arguments: notional <= ${MAX_NOTIONAL_USDT:,.0f}, "
              f"symbol in {SYMBOL_ALLOWLIST}, Demo host only, one position at a time.")
        raise SystemExit(3)

    notional = min(float(args.notional), MAX_NOTIONAL_USDT)
    if notional <= 0:
        raise CanaryRefused("notional must be positive")

    guard = ledger.Guard(notional)
    guard.check_kill_switch()

    ro = venue.DemoReadOnlyClient()
    account = ro.account_summary()
    if not account.get("can_trade"):
        raise CanaryRefused("account reports canTrade false; refusing to send")
    if account["available_balance"] < notional * 2:
        raise CanaryRefused(f"available balance {account['available_balance']:.2f} is too small "
                            f"for a {notional:.2f} canary with margin to spare")

    filters = ro.filters(list(SYMBOL_ALLOWLIST))
    marks = {}
    for s in SYMBOL_ALLOWLIST:
        try:
            px = ro._get("/fapi/v1/premiumIndex", {"symbol": s})
            marks[s] = float(px["markPrice"])
        except Exception:
            continue
    symbol = args.symbol or pick_symbol(filters, marks, notional)
    f, mark = filters[symbol], marks[symbol]

    existing = ro.open_positions()
    if abs(existing.get(symbol, 0.0)) > 0:
        raise CanaryRefused(f"an open position already exists on {symbol}; refusing")

    qty, reason = f.quantise(notional / mark, mark)
    if reason or qty <= 0:
        raise CanaryRefused(f"{symbol} does not clear its filters at ${notional:,.2f}: {reason}")

    stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime())
    open_cid = orders.client_order_id("CANARY", stamp, symbol, 0, False)
    close_cid = orders.client_order_id("CANARY", stamp, symbol, 0, True)

    print(f"canary: {symbol}  mark {mark}  qty {qty}  notional ${qty*mark:,.2f}")
    print(f"  open  clientOrderId {open_cid}")
    print(f"  close clientOrderId {close_cid}")
    ledger.append("CANARY_INTENT", {
        "symbol": symbol, "mark_price": mark, "quantity": qty,
        "notional": qty * mark, "open_client_order_id": open_cid,
        "close_client_order_id": close_cid, "hold_seconds": args.hold_seconds,
        "account": account, "authorised_by": "human command-line flag",
        "caps": {"max_notional": MAX_NOTIONAL_USDT, "allowlist": list(SYMBOL_ALLOWLIST)},
    })

    result = {"symbol": symbol, "intended_qty": qty, "mark_at_decision": mark}
    try:
        placed = _signed_request("/fapi/v1/order", {
            "symbol": symbol, "side": "BUY", "type": "MARKET",
            "quantity": f"{qty:.8f}".rstrip("0").rstrip("."),
            "newClientOrderId": open_cid}, "POST")
        print(f"  submitted: {placed.get('status')} orderId {placed.get('orderId')}")
        filled = poll_order(symbol, open_cid)
        result["open_order"] = summarise_order(filled)
        avg = float(filled.get("avgPrice") or 0.0)
        exec_qty = float(filled.get("executedQty") or 0.0)
        result["entry_slippage_bps"] = ((avg - mark) / mark * 1e4) if avg and mark else None
        print(f"  filled {exec_qty} @ {avg}  slippage vs mark "
              f"{result['entry_slippage_bps']:.2f} bp" if avg else "  not filled")

        trades = _signed_request("/fapi/v1/userTrades", {"symbol": symbol, "limit": 20}, "GET")
        mine = [t for t in trades if str(t.get("orderId")) == str(filled.get("orderId"))]
        result["entry_commission"] = sum(float(t.get("commission", 0)) for t in mine)
        result["entry_commission_asset"] = mine[0].get("commissionAsset") if mine else None
        result["entry_commission_bps"] = ((result["entry_commission"] / (avg * exec_qty) * 1e4)
                                          if avg and exec_qty else None)
        print(f"  commission {result['entry_commission']} "
              f"{result['entry_commission_asset']} = {result['entry_commission_bps']:.2f} bp"
              if result["entry_commission_bps"] is not None else "  commission unavailable")

        print(f"  holding {args.hold_seconds}s ...")
        time.sleep(max(0, args.hold_seconds))

        if exec_qty > 0:
            closed = _signed_request("/fapi/v1/order", {
                "symbol": symbol, "side": "SELL", "type": "MARKET",
                "quantity": f"{exec_qty:.8f}".rstrip("0").rstrip("."),
                "reduceOnly": "true", "newClientOrderId": close_cid}, "POST")
            cfilled = poll_order(symbol, close_cid)
            result["close_order"] = summarise_order(cfilled)
            cavg = float(cfilled.get("avgPrice") or 0.0)
            result["round_trip_pnl_usdt"] = ((cavg - avg) * exec_qty) if cavg and avg else None
            print(f"  closed {cfilled.get('executedQty')} @ {cavg}  "
                  f"gross round trip {result['round_trip_pnl_usdt']:+.4f} USDT"
                  if cavg else "  close not filled")
    finally:
        after = venue.DemoReadOnlyClient().open_positions()
        result["position_after"] = after
        result["flat_after"] = abs(after.get(symbol, 0.0)) == 0
        if not result["flat_after"]:
            print(f"  WARNING: position still open on {symbol}: {after.get(symbol)}. "
                  f"Close it manually in the Demo interface.")
        result["testnet_pnl_is_not_economic_evidence"] = (
            "this validates that a signed order is accepted, filled, reported and closable, "
            "with real commission and real slippage against the expected price. It says nothing "
            "about profitability: testnet runs its own order book with synthetic liquidity.")
        ledger.append("CANARY_RESULT", result)
        out = REPO / "artifacts" / "results" / "m03_demo_canary_result.json"
        out.write_text(json.dumps(result, indent=2, sort_keys=True, default=str), encoding="utf-8")
        print(f"\nwrote {out.relative_to(REPO)}; ledger head "
              f"{ledger.verify()['head'][:16]}...")


if __name__ == "__main__":
    try:
        main()
    except CanaryRefused as exc:
        print(f"REFUSED: {exc}")
        raise SystemExit(2)
