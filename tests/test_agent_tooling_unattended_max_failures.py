"""Hidden audit tests for unattended_loop: zero max_failures with passing gates.

Self-contained CPU-only pytest module. Target repository location:
AUDIT_REPO env var (defaults to the main repo path).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True

REPO = Path(os.environ.get(
    "AUDIT_REPO",
    r"C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean",
)).resolve()
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import research.unattended_loop as loop  # noqa: E402


class DummyGate:
    def __init__(self, name: str):
        self.name = name


def _ok():
    return {"passed": 1, "total": 1}


def _bad():
    return {"passed": 0, "total": 1}


def _no_notify(*_):
    return None


def test_passing_gate_completes_when_max_failures_zero(monkeypatch):
    monkeypatch.setattr(loop, "validate", lambda gate: [])
    calls = []

    def run_fn(gate, url):
        calls.append(gate.name)
        return _ok()

    result = loop.run_session(
        [DummyGate("a")], "http://fake", threshold=0.8,
        max_failures=0, run_fn=run_fn, notify=_no_notify)
    assert result.stopped_reason == "completed"
    assert result.pass_rate == 1.0
    assert calls == ["a"]
    assert result.ran[0]["passed"] is True


def test_all_passing_gates_run_when_max_failures_zero(monkeypatch):
    monkeypatch.setattr(loop, "validate", lambda gate: [])
    calls = []

    def run_fn(gate, url):
        calls.append(gate.name)
        return _ok()

    result = loop.run_session(
        [DummyGate("a"), DummyGate("b")], "http://fake", threshold=0.8,
        max_failures=0, run_fn=run_fn, notify=_no_notify)
    assert result.stopped_reason == "completed"
    assert calls == ["a", "b"]
    assert len(result.ran) == 2


def test_cli_completes_with_zero_max_failures(monkeypatch, tmp_path):
    monkeypatch.setattr(loop, "discover", lambda *_: [DummyGate("a")])
    monkeypatch.setattr(loop, "validate", lambda gate: [])
    monkeypatch.setattr(loop, "run_gate", lambda gate, url: _ok())
    out = tmp_path / "result.json"
    rc = loop.main([
        "--gates", "a", "--url", "http://fake",
        "--max-failures", "0", "--out", str(out),
    ])
    assert rc == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["stopped_reason"] == "completed"
    assert payload["pass_rate"] == 1.0


def test_failing_gate_still_stops_with_zero_max_failures_control(monkeypatch):
    monkeypatch.setattr(loop, "validate", lambda gate: [])
    calls = []

    def run_fn(gate, url):
        calls.append(gate.name)
        return _bad()

    result = loop.run_session(
        [DummyGate("a"), DummyGate("b")], "http://fake", threshold=0.0,
        max_failures=0, run_fn=run_fn, notify=_no_notify)
    assert result.stopped_reason == "too-many-failures"
    assert calls == ["a"]


def test_passing_gates_complete_with_default_max_failures_control(monkeypatch):
    monkeypatch.setattr(loop, "validate", lambda gate: [])
    calls = []

    def run_fn(gate, url):
        calls.append(gate.name)
        return _ok()

    result = loop.run_session(
        [DummyGate("a"), DummyGate("b")], "http://fake", threshold=0.8,
        max_failures=2, run_fn=run_fn, notify=_no_notify)
    assert result.stopped_reason == "completed"
    assert calls == ["a", "b"]
    assert result.pass_rate == 1.0


def test_two_consecutive_failures_stop_control(monkeypatch):
    monkeypatch.setattr(loop, "validate", lambda gate: [])
    calls = []

    def run_fn(gate, url):
        calls.append(gate.name)
        return _bad()

    result = loop.run_session(
        [DummyGate("a"), DummyGate("b"), DummyGate("c")], "http://fake",
        threshold=0.0, max_failures=2, run_fn=run_fn, notify=_no_notify)
    assert result.stopped_reason == "too-many-failures"
    assert calls == ["a", "b"]
