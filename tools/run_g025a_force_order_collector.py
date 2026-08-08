"""Persistent read-only Binance forced-order collector frozen by G025A."""

from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import time
from urllib.parse import urlparse

import websocket


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "forward" / "g025_force_orders"
STATE = OUT / "state.json"
URL = "wss://dstream.binance.com/ws/!forceOrder@arr"
USDM = {
    "AAVEUSDT", "ADAUSDT", "ALGOUSDT", "APEUSDT", "APTUSDT", "ATOMUSDT",
    "AVAXUSDT", "AXSUSDT", "BCHUSDT", "BNBUSDT", "BTCUSDT", "DOGEUSDT",
    "DOTUSDT", "EGLDUSDT", "EOSUSDT", "ETCUSDT", "ETHUSDT", "FILUSDT",
    "FTMUSDT", "GMTUSDT", "LINKUSDT", "LTCUSDT", "MANAUSDT", "MATICUSDT",
    "NEARUSDT", "OPUSDT", "ROSEUSDT", "RUNEUSDT", "SANDUSDT", "SOLUSDT",
    "UNIUSDT", "XLMUSDT", "XRPUSDT",
}
COINM_PAIRS = {symbol.removesuffix("USDT") + "USD" for symbol in USDM}


def guard_url(url: str = URL) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "wss" or parsed.hostname != "dstream.binance.com" or parsed.path != "/ws/!forceOrder@arr":
        raise ValueError("G025A exact WebSocket URL guard failed")
    if parsed.query or parsed.fragment or parsed.username or parsed.password:
        raise ValueError("G025A WebSocket URL contains forbidden components")


def _number(value: object, name: str) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid numeric field {name}") from exc
    if not math.isfinite(parsed) or parsed < 0:
        raise ValueError(f"invalid numeric field {name}")
    return parsed


def canonical_record(payload: object, receipt: datetime) -> dict | None:
    if not isinstance(payload, dict) or payload.get("e") != "forceOrder":
        raise ValueError("unexpected event type")
    order = payload.get("o")
    if not isinstance(order, dict):
        raise ValueError("missing order payload")
    # The 2026 live merged stream places `st` inside `o`, while the current
    # official example renders it at the event level. Accept only those two
    # documented/observed locations and preserve a single canonical field.
    st = int(order.get("st", payload.get("st", 0)))
    if st not in (1, 2):
        raise ValueError("unexpected symbol type")
    symbol, pair = str(order.get("s", "")), str(order.get("ps", ""))
    if (st == 1 and symbol not in USDM) or (st == 2 and pair not in COINM_PAIRS):
        return None
    side = str(order.get("S", ""))
    if side not in ("BUY", "SELL"):
        raise ValueError("unexpected liquidation side")
    values = {
        "original_quantity": _number(order.get("q"), "q"),
        "price": _number(order.get("p"), "p"),
        "average_price": _number(order.get("ap"), "ap"),
        "last_fill_quantity": _number(order.get("l"), "l"),
        "accumulated_fill_quantity": _number(order.get("z"), "z"),
    }
    event_ms, trade_ms = int(payload.get("E", 0)), int(order.get("T", 0))
    if event_ms <= 0 or trade_ms <= 0:
        raise ValueError("invalid event timestamp")
    return {
        "receipt_time_utc": receipt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "event_time_ms": event_ms,
        "trade_time_ms": trade_ms,
        "st": st,
        "symbol": symbol,
        "pair": pair,
        "side": side,
        "order_type": str(order.get("o", "")),
        "time_in_force": str(order.get("f", "")),
        **values,
        "status": str(order.get("X", "")),
    }


def _atomic_state(state: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    temporary = STATE.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(STATE)


def _append(record: dict) -> None:
    day = record["receipt_time_utc"][:10]
    path = OUT / f"{day}.jsonl"
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")
        handle.flush()


def main() -> int:
    guard_url()
    OUT.mkdir(parents=True, exist_ok=True)
    state = {
        "contract": "artifacts/freezes/g025a_live_force_order_collection_contract.json",
        "started_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "connection_state": "STARTING",
        "last_receipt_utc": None,
        "accepted": 0,
        "outside_universe": 0,
        "rejected_malformed": 0,
        "exact_duplicates_suppressed": 0,
        "reconnects": 0,
    }
    seen_queue: deque[str] = deque(maxlen=10_000)
    seen = set()
    backoff = 1.0
    while True:
        connection = None
        try:
            state["connection_state"] = "CONNECTING"
            _atomic_state(state)
            connection = websocket.create_connection(URL, timeout=15, enable_multithread=False)
            state["connection_state"] = "CONNECTED"
            state["connected_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            _atomic_state(state)
            backoff = 1.0
            while True:
                try:
                    message = connection.recv()
                except websocket.WebSocketTimeoutException:
                    state["heartbeat_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
                    _atomic_state(state)
                    continue
                receipt = datetime.now(timezone.utc)
                try:
                    payload = json.loads(message)
                    record = canonical_record(payload, receipt)
                except (ValueError, TypeError, json.JSONDecodeError):
                    state["rejected_malformed"] += 1
                    continue
                if record is None:
                    state["outside_universe"] += 1
                    continue
                canonical = json.dumps({key: value for key, value in record.items() if key != "receipt_time_utc"}, sort_keys=True)
                digest = hashlib.sha256(canonical.encode()).hexdigest()
                if digest in seen:
                    state["exact_duplicates_suppressed"] += 1
                    continue
                if len(seen_queue) == seen_queue.maxlen:
                    seen.discard(seen_queue[0])
                seen_queue.append(digest)
                seen.add(digest)
                _append(record)
                state["accepted"] += 1
                state["last_receipt_utc"] = record["receipt_time_utc"]
                state["heartbeat_utc"] = record["receipt_time_utc"]
                _atomic_state(state)
        except (OSError, websocket.WebSocketException):
            state["connection_state"] = "RECONNECTING"
            state["reconnects"] += 1
            state["heartbeat_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            _atomic_state(state)
            time.sleep(backoff)
            backoff = min(60.0, backoff * 2)
        finally:
            if connection is not None:
                connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
