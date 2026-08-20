from datetime import timedelta
import socket

import pytest

from tools.acquire_g023_coinbase_5m import (
    CHUNK_CANDLES, GRANULARITY_SECONDS, HOST, PRODUCTS, START, STOP,
    _coinbase_ipv4_getaddrinfo, _guard_request, _tasks,
)


def test_guard_refuses_product_and_sealed_time():
    with pytest.raises(ValueError):
        _guard_request("XRP-USD", START, START + timedelta(minutes=5))
    with pytest.raises(ValueError):
        _guard_request(PRODUCTS[0], STOP, STOP + timedelta(minutes=5))


def test_tasks_cover_only_frozen_window_and_chunk_size():
    tasks = _tasks()
    assert tasks
    for product, start, stop in tasks:
        _guard_request(product, start, stop)
        assert START <= start < stop <= STOP
        assert (stop - start).total_seconds() <= CHUNK_CANDLES * GRANULARITY_SECONDS


def test_coinbase_resolution_is_ipv4_only():
    answers = _coinbase_ipv4_getaddrinfo(HOST, 443, type=socket.SOCK_STREAM)
    assert answers
    assert all(answer[0] == socket.AF_INET for answer in answers)
