"""Hidden tests for doctor.check_port invalid port handling.

Defect: check_port catches only OSError around socket.bind. Out-of-range ports
such as 70000, 65536 or -1 make bind raise OverflowError, and non-integer
ports raise TypeError, so the doctor command leaks an exception instead of
returning a fail Check.
"""
from __future__ import annotations

import socket

import pytest

from atomzero.doctor import Check, check_port, render


@pytest.mark.parametrize("port", [70000, 65536, -1, 999999])
def test_out_of_range_port_returns_fail_check(port):
    result = check_port("127.0.0.1", port)
    assert isinstance(result, Check)
    assert result.name == "port"
    assert result.status == "fail"
    assert "not available" in result.detail


@pytest.mark.parametrize("port", ["8013", None, 8013.5])
def test_non_integer_port_returns_fail_check(port):
    result = check_port("127.0.0.1", port)
    assert result.status == "fail"
    assert "not available" in result.detail


def test_invalid_port_renders_as_fail_summary():
    text = render([check_port("127.0.0.1", 70000)])
    assert "[FAIL]" in text
    assert "summary: 1 fail" in text


def test_control_free_port_is_ok():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    result = check_port("127.0.0.1", port)
    assert result.status == "ok"
    assert "is free" in result.detail


def test_control_port_zero_is_ok():
    assert check_port("127.0.0.1", 0).status == "ok"
