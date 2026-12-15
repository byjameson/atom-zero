"""Tests for the bounded unattended gate runner."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import research.unattended_loop as loop


class DummyGate:
    def __init__(self, name):
        self.name = name


def _ok():
    return {"passed": 1, "total": 1}


def _bad():
    return {"passed": 0, "total": 1}


def test_stops_below_threshold(monkeypatch):
    monkeypatch.setattr(loop, "validate", lambda gate: [])
    calls = []

    def run_fn(gate, url):
        calls.append(gate.name)
        return _bad() if len(calls) == 1 else _ok()

    result = loop.run_session([DummyGate("a"), DummyGate("b")],
                              "http://fake", threshold=0.8,
                              max_failures=5, run_fn=run_fn,
                              notify=lambda *_: None)
    assert result.stopped_reason == "below-threshold"
    assert calls == ["a"]
    assert result.ran[0]["passed"] is False


def test_stops_after_consecutive_failures(monkeypatch):
    monkeypatch.setattr(loop, "validate", lambda gate: [])
    calls = []

    def run_fn(gate, url):
        calls.append(gate.name)
        return _bad()

    result = loop.run_session(
        [DummyGate("a"), DummyGate("b"), DummyGate("c")],
        "http://fake", threshold=0.0, max_failures=2, run_fn=run_fn,
        notify=lambda *_: None)
    assert result.stopped_reason == "too-many-failures"
    assert calls == ["a", "b"]


def test_completed_and_cleanup_runs(monkeypatch):
    monkeypatch.setattr(loop, "validate", lambda gate: [])
    cleaned = []

    def run_fn(gate, url):
        return _ok()

    result = loop.run_session([DummyGate("a")], "http://fake",
                              threshold=0.8, max_failures=2, run_fn=run_fn,
                              cleanup=lambda: cleaned.append(True),
                              notify=lambda *_: None)
    assert result.stopped_reason == "completed"
    assert result.pass_rate == 1.0
    assert cleaned == [True]


def test_cleanup_runs_when_runner_raises(monkeypatch):
    monkeypatch.setattr(loop, "validate", lambda gate: [])
    cleaned = []

    def run_fn(gate, url):
        raise RuntimeError("endpoint down")

    try:
        loop.run_session([DummyGate("a")], "http://fake", run_fn=run_fn,
                         cleanup=lambda: cleaned.append(True),
                         notify=lambda *_: None)
    except RuntimeError:
        pass
    else:
        raise AssertionError("runner error must propagate")
    assert cleaned == [True]

def test_all_blocked_marks_no_runnable(monkeypatch):
    monkeypatch.setattr(loop, "validate", lambda gate: ["already consumed"])
    result = loop.run_session([DummyGate("a")], "http://fake",
                              run_fn=lambda gate, url: _ok(),
                              notify=lambda *_: None)
    assert result.stopped_reason == "no-runnable"
    assert result.ran[0]["blocked"] == "already consumed"
    assert result.pass_rate == 0.0


def _marker_cmd(marker):
    return (f'"{sys.executable}" -c "import pathlib; '
            f'pathlib.Path({str(marker)!r}).write_text(\'ok\')"')


def test_cli_runs_cleanup_command_and_writes_out(monkeypatch, tmp_path):
    monkeypatch.setattr(loop, "discover",
                        lambda *_: [DummyGate("a")])
    monkeypatch.setattr(loop, "validate", lambda gate: [])
    monkeypatch.setattr(loop, "run_gate", lambda gate, url: _ok())
    marker = tmp_path / "cleaned.txt"
    out = tmp_path / "result.json"
    rc = loop.main(["--gates", "a", "--url", "http://fake",
                    "--cleanup-cmd", _marker_cmd(marker),
                    "--out", str(out)])
    assert rc == 0
    assert marker.exists()
    assert out.exists()
    assert json.loads(out.read_text(encoding="utf-8"))["stopped_reason"] == "completed"


def test_cli_runs_cleanup_command_when_runner_raises(monkeypatch, tmp_path):
    monkeypatch.setattr(loop, "discover",
                        lambda *_: [DummyGate("a")])
    monkeypatch.setattr(loop, "validate", lambda gate: [])

    def boom(gate, url):
        raise RuntimeError("endpoint down")

    monkeypatch.setattr(loop, "run_gate", boom)
    marker = tmp_path / "cleaned-on-error.txt"
    with pytest.raises(RuntimeError):
        loop.main(["--gates", "a", "--url", "http://fake",
                   "--cleanup-cmd", _marker_cmd(marker)])
    assert marker.exists()
