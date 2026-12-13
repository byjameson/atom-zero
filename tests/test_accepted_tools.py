"""Tests for the product routing of accepted v26 code tools."""
from __future__ import annotations

import json
import threading
import urllib.request
from contextlib import contextmanager
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from atomzero import chat_server
from atomzero.accepted_tools import (
    AcceptedToolError,
    load_tools,
    route_accepted_tool,
)
from atomzero.tool_registry import code_sha256
from research.tool_adapter_v26_fivedomain import FIB_CODES
from research.tool_adapter_v26_fourdomain import COLLATZ_CODES
from research.tool_adapter_v26_sixdomain import FACT_CODES
from research.tool_adapter_v27_sevendomain import PRIME_CODES
from research.tool_adapter_v28_eightdomain import MODPOW_CODES
from research.tool_adapter_v26_threedomain import GCD_CODES
from research.factorial_tool_tests import factorial as factorial_value
from research.prime_tool_tests import prime_count as prime_value
from research.modpow_tool_tests import mod_pow as modpow_value
from research.fibonacci_tool_tests import fib as fib_value

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data" / "tool_registry"


@contextmanager
def agent_server():
    old = dict(chat_server._state)
    server = None
    thread = None
    chat_server._state.clear()
    chat_server._state.update({
        "safety": None, "name": "test", "params": 0, "config": {},
        "metrics": {"requests": 0},
    })
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 0), chat_server.Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        yield server.server_port
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
        if thread is not None:
            thread.join(timeout=5)
            assert not thread.is_alive()
        chat_server._state.clear()
        chat_server._state.update(old)


def post_agent(port: int, payload: dict) -> dict:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/agent/chat",
        data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def test_time_tool_route_is_exact():
    routed = route_accepted_tool(
        "What time is 23:50 plus 20 minutes? End with 'Answer: HH:MM'.")
    assert routed["handled"] is True
    assert routed["answer"] == "Answer: 00:10"
    assert routed["kind"] == "time_add_minutes"


def test_date_tool_route_is_exact():
    routed = route_accepted_tool(
        "What day of the week is 2026-12-13? "
        "End with 'Answer: Weekday'.")
    assert routed["handled"] is True
    assert routed["answer"] == "Answer: Sunday"
    assert routed["kind"] == "date_weekday"


def test_invalid_date_is_not_routed():
    assert route_accepted_tool(
        "What day of the week is 2026-02-30? "
        "End with 'Answer: Weekday'.")["handled"] is False


def test_invalid_time_is_not_routed():
    for prompt in (
        "What time is 99:99 plus 20 minutes? End with 'Answer: HH:MM'.",
        "What time is 24:00 plus 20 minutes? End with 'Answer: HH:MM'.",
    ):
        assert route_accepted_tool(prompt)["handled"] is False


def test_agent_chat_endpoint_routes_accepted_tool():
    with agent_server() as port:
        payload = post_agent(port, {
            "session_id": "test",
            "message": ("What time is 23:50 plus 20 minutes? "
                        "End with 'Answer: HH:MM'."),
        })
    assert payload["source"] == "accepted_tool"
    assert payload["reply"] == "Answer: 00:10"
    assert payload["tool_calls"][0]["tool"] == "time_add_minutes"


def test_agent_chat_null_message_falls_back_to_messages():
    with agent_server() as port:
        payload = post_agent(port, {
            "session_id": "test",
            "message": None,
            "messages": [{
                "role": "user",
                "content": ("What time is 23:50 plus 20 minutes? "
                            "End with 'Answer: HH:MM'."),
            }],
        })
    assert payload["source"] == "accepted_tool"
    assert payload["reply"] == "Answer: 00:10"


def test_agent_chat_endpoint_routes_date_tool():
    with agent_server() as port:
        payload = post_agent(port, {
            "session_id": "test",
            "message": ("What day of the week is 2026-12-13? "
                        "End with 'Answer: Weekday'."),
        })
    assert payload["source"] == "accepted_tool"
    assert payload["reply"] == "Answer: Sunday"
    assert payload["tool_calls"][0]["tool"] == "date_weekday"


def test_agent_chat_endpoint_routes_gcd_tool():
    with agent_server() as port:
        payload = post_agent(port, {
            "session_id": "test",
            "message": ("What is the greatest common divisor of 84 and 132? "
                        "End with 'Answer: <integer>'."),
        })
    assert payload["source"] == "accepted_tool"
    assert payload["reply"] == "Answer: 12"
    assert payload["tool_calls"][0]["tool"] == "gcd_integer"


def test_agent_chat_endpoint_routes_collatz_tool():
    with agent_server() as port:
        payload = post_agent(port, {
            "session_id": "test",
            "message": ("How many Collatz steps does 27 take to reach 1? "
                        "End with 'Answer: <integer>'."),
        })
    assert payload["source"] == "accepted_tool"
    assert payload["reply"] == "Answer: 111"
    assert payload["tool_calls"][0]["tool"] == "collatz_integer"


def test_agent_chat_endpoint_routes_fibonacci_tool():
    with agent_server() as port:
        payload = post_agent(port, {
            "session_id": "test",
            "message": ("What is F(50) in the Fibonacci sequence, where "
                        "F(0)=0 and F(1)=1? End with 'Answer: <integer>'."),
        })
    assert payload["source"] == "accepted_tool"
    assert payload["reply"] == "Answer: 12586269025"
    assert payload["tool_calls"][0]["tool"] == "fibonacci_integer"


def test_unrelated_prompts_are_not_routed():
    for prompt in (
        "What time is it?",
        "What time is 23:50 plus 20 minutes?",
        "What day of the week is 2026-12-13?",
        "Add 20 minutes to 23:50 and explain.",
        "",
    ):
        assert route_accepted_tool(prompt)["handled"] is False


def test_bundled_hashes_match_registry():
    payload = json.loads(
        (ROOT / "src" / "atomzero" / "accepted_tools.json")
        .read_text(encoding="utf-8"))
    registry = {path.stem: json.loads(path.read_text(encoding="utf-8"))
                for path in REGISTRY.glob("*.json")}
    for item in payload["tools"]:
        entry = registry.get(item["name"])
        assert entry is not None, item["name"]
        assert entry["status"] == "accepted"
        assert entry["code"] == item["code"]
        assert entry["code_sha256"] == item["code_sha256"]


def test_gcd_route_with_temp_package(tmp_path):
    payload = {"schema": 1, "tools": [{
        "name": "gcd_integer", "function": "gcd", "version": 4,
        "code": GCD_CODES[0],
        "code_sha256": code_sha256(GCD_CODES[0]),
        "provenance": {"stage": "three-domain-adapter"},
    }]}
    path = tmp_path / "accepted_tools.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    tools = load_tools(path)
    routed = route_accepted_tool(
        "What is the greatest common divisor of 84 and 132? "
        "End with 'Answer: <integer>'.", tools)
    assert routed["handled"] is True
    assert routed["answer"] == "Answer: 12"
    assert routed["kind"] == "gcd_integer"
    assert route_accepted_tool(
        "What is the greatest common divisor of 0 and 5? "
        "End with 'Answer: <integer>'.", tools)["handled"] is False


def test_collatz_route_with_temp_package(tmp_path):
    payload = {"schema": 1, "tools": [{
        "name": "collatz_integer", "function": "collatz_steps",
        "version": 5, "code": COLLATZ_CODES[0],
        "code_sha256": code_sha256(COLLATZ_CODES[0]),
        "provenance": {"stage": "four-domain-adapter"},
    }]}
    path = tmp_path / "accepted_tools.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    tools = load_tools(path)
    routed = route_accepted_tool(
        "How many Collatz steps does 27 take to reach 1? "
        "End with 'Answer: <integer>'.", tools)
    assert routed["handled"] is True
    assert routed["answer"] == "Answer: 111"
    assert routed["kind"] == "collatz_integer"
    assert route_accepted_tool(
        "How many Collatz steps does 0 take to reach 1? "
        "End with 'Answer: <integer>'.", tools)["handled"] is False


def test_fibonacci_route_with_temp_package(tmp_path):
    payload = {"schema": 1, "tools": [{
        "name": "fibonacci_integer", "function": "fib", "version": 6,
        "code": FIB_CODES[0],
        "code_sha256": code_sha256(FIB_CODES[0]),
        "provenance": {"stage": "five-domain-adapter"},
    }]}
    path = tmp_path / "accepted_tools.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    tools = load_tools(path)
    routed = route_accepted_tool(
        "What is F(50) in the Fibonacci sequence, where F(0)=0 "
        "and F(1)=1? End with 'Answer: <integer>'.", tools)
    assert routed["handled"] is True
    assert routed["answer"] == "Answer: 12586269025"
    assert routed["kind"] == "fibonacci_integer"
    assert route_accepted_tool(
        "What is F(0) in the Fibonacci sequence, where F(0)=0 "
        "and F(1)=1? End with 'Answer: <integer>'.", tools)["answer"] == \
        "Answer: 0"
    assert route_accepted_tool(
        "What is F(-1) in the Fibonacci sequence, where F(0)=0 "
        "and F(1)=1? End with 'Answer: <integer>'.", tools)["handled"] is False
    routed = route_accepted_tool(
        "What is F(350) in the Fibonacci sequence, where F(0)=0 "
        "and F(1)=1? End with 'Answer: <integer>'.", tools)
    assert routed["answer"] == f"Answer: {fib_value(350)}"


def test_factorial_route_with_temp_package(tmp_path):
    payload = {"schema": 1, "tools": [{
        "name": "factorial_integer", "function": "factorial", "version": 7,
        "code": FACT_CODES[0],
        "code_sha256": code_sha256(FACT_CODES[0]),
        "provenance": {"stage": "six-domain-adapter"},
    }]}
    path = tmp_path / "accepted_tools.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    tools = load_tools(path)
    routed = route_accepted_tool(
        "What is 10 factorial? End with 'Answer: <integer>'.", tools)
    assert routed["handled"] is True
    assert routed["answer"] == "Answer: 3628800"
    assert routed["kind"] == "factorial_integer"
    assert route_accepted_tool(
        "What is 0 factorial? End with 'Answer: <integer>'.", tools)[
        "answer"] == "Answer: 1"
    assert route_accepted_tool(
        "What is -1 factorial? End with 'Answer: <integer>'.", tools)[
        "handled"] is False
    routed = route_accepted_tool(
        "What is 250 factorial? End with 'Answer: <integer>'.", tools)
    assert routed["answer"] == f"Answer: {factorial_value(250)}"


def test_prime_count_route_with_temp_package(tmp_path):
    payload = {"schema": 1, "tools": [{
        "name": "prime_integer", "function": "prime_count", "version": 8,
        "code": PRIME_CODES[0],
        "code_sha256": code_sha256(PRIME_CODES[0]),
        "provenance": {"stage": "seven-domain-adapter"},
    }]}
    path = tmp_path / "accepted_tools.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    tools = load_tools(path)
    routed = route_accepted_tool(
        "How many primes are there up to 30? "
        "End with 'Answer: <integer>'.", tools)
    assert routed["handled"] is True
    assert routed["answer"] == "Answer: 10"
    assert routed["kind"] == "prime_integer"
    assert route_accepted_tool(
        "How many primes are there up to 0? "
        "End with 'Answer: <integer>'.", tools)["answer"] == "Answer: 0"
    assert route_accepted_tool(
        "How many primes are there up to 1000? "
        "End with 'Answer: <integer>'.", tools)[
        "answer"] == f"Answer: {prime_value(1000)}"
    assert route_accepted_tool(
        "How many primes are there up to -1? "
        "End with 'Answer: <integer>'.", tools)["handled"] is False
    assert route_accepted_tool(
        "How many primes are there up to 1000000000? "
        "End with 'Answer: <integer>'.", tools)["handled"] is False


def test_modpow_route_with_temp_package(tmp_path):
    payload = {"schema": 1, "tools": [{
        "name": "modpow_integer", "function": "mod_pow", "version": 9,
        "code": MODPOW_CODES[0],
        "code_sha256": code_sha256(MODPOW_CODES[0]),
        "provenance": {"stage": "eight-domain-adapter"},
    }]}
    path = tmp_path / "accepted_tools.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    tools = load_tools(path)
    routed = route_accepted_tool(
        "What is 2^10 mod 1000? End with 'Answer: <integer>'.", tools)
    assert routed["handled"] is True
    assert routed["answer"] == "Answer: 24"
    assert routed["kind"] == "modpow_integer"
    assert route_accepted_tool(
        "What is 0^0 mod 7? End with 'Answer: <integer>'.", tools)[
        "answer"] == "Answer: 1"
    routed = route_accepted_tool(
        "What is 123^456 mod 789? End with 'Answer: <integer>'.", tools)
    assert routed["answer"] == f"Answer: {modpow_value(123, 456, 789)}"
    assert route_accepted_tool(
        "What is 2^1000000000 mod 1000? "
        "End with 'Answer: <integer>'.", tools)["handled"] is False
    assert route_accepted_tool(
        "What is 2^10 mod 0? End with 'Answer: <integer>'.", tools)[
        "handled"] is False
    assert route_accepted_tool(
        "What is 5^0 mod 1? End with 'Answer: <integer>'.", tools)[
        "handled"] is False


def test_tampered_code_is_rejected(tmp_path):
    payload = json.loads(
        (ROOT / "src" / "atomzero" / "accepted_tools.json")
        .read_text(encoding="utf-8"))
    payload["tools"][0]["code"] += "\n# tampered"
    path = tmp_path / "accepted_tools.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(AcceptedToolError):
        load_tools(path)
