"""Hidden audit tests for gate_loop: --run summary success validation.

Self-contained CPU-only pytest module. Target repository location:
AUDIT_REPO env var (defaults to the main repo path; tests write only tmp_path).
"""
from __future__ import annotations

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

import research.gate_loop as gl  # noqa: E402


class DummyGate:
    def __init__(self, name: str):
        self.name = name


def _run(monkeypatch, summary):
    monkeypatch.setattr(gl, "discover", lambda *_: [DummyGate("g")])
    monkeypatch.setattr(gl, "validate", lambda gate: [])
    calls = []

    def fake_run_gate(gate, url, timeout=900):
        calls.append((gate.name, url, timeout))
        return summary

    monkeypatch.setattr(gl, "run_gate", fake_run_gate)
    rc = gl.main([
        "--gate", "g", "--run", "--url", "http://fake/generate",
        "--timeout", "7",
    ])
    return rc, calls


def test_run_empty_summary_returns_nonzero(monkeypatch):
    rc, calls = _run(monkeypatch, {})
    assert rc == 1
    assert calls == [("g", "http://fake/generate", 7)]


def test_run_zero_total_summary_returns_nonzero(monkeypatch):
    rc, _ = _run(monkeypatch, {"passed": 0, "total": 0})
    assert rc == 1


def test_run_null_summary_fields_return_nonzero(monkeypatch):
    rc, _ = _run(monkeypatch, {"passed": None, "total": None})
    assert rc == 1


def test_run_negative_total_summary_returns_nonzero(monkeypatch):
    rc, _ = _run(monkeypatch, {"passed": -1, "total": -1})
    assert rc == 1


def test_run_boolean_total_summary_returns_nonzero(monkeypatch):
    rc, _ = _run(monkeypatch, {"passed": True, "total": True})
    assert rc == 1


def test_run_float_zero_total_summary_returns_nonzero(monkeypatch):
    rc, _ = _run(monkeypatch, {"passed": 0.0, "total": 0.0})
    assert rc == 1


def test_run_passing_summary_returns_zero_control(monkeypatch):
    rc, _ = _run(monkeypatch, {"passed": 2, "total": 2})
    assert rc == 0


def test_run_partial_summary_returns_nonzero_control(monkeypatch):
    rc, _ = _run(monkeypatch, {"passed": 1, "total": 2})
    assert rc == 1


def test_run_missing_passed_returns_nonzero_control(monkeypatch):
    rc, _ = _run(monkeypatch, {"total": 2})
    assert rc == 1


def test_run_missing_total_returns_nonzero_control(monkeypatch):
    rc, _ = _run(monkeypatch, {"passed": 2})
    assert rc == 1


def test_run_zero_total_positive_passed_returns_nonzero_control(monkeypatch):
    rc, _ = _run(monkeypatch, {"passed": 1, "total": 0})
    assert rc == 1
