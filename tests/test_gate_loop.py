"""Tests for the deterministic gate orchestrator."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from research.gate_loop import (
    consumed, discover, expected_verdict, run_gate, validate)


def _gate_package(root: Path, version: int = 99, complete: bool = True):
    folder = root / "data" / f"cava_selfmaint_v{version}"
    (folder / "hidden").mkdir(parents=True)
    (folder / "issues").mkdir()
    if complete:
        (folder / "run_gate.py").write_text(
            "print('runner')\n", encoding="utf-8")
        (folder / "reference_patch.py").write_text(
            "print('reference')\n", encoding="utf-8")
        (folder / "hidden" / "test_t1.py").write_text(
            "def test_ok():\n    assert True\n", encoding="utf-8")
        (folder / "issues" / "t1.md").write_text("issue\n", encoding="utf-8")
    docs = root / "docs"
    docs.mkdir(exist_ok=True)
    (docs / f"PREREG_CAVA_AGENT_SELFMAINT_V{version}.md").write_text(
        "prereg\n", encoding="utf-8")
    return folder


def test_discover_and_validate_complete_gate(tmp_path):
    _gate_package(tmp_path, version=99)
    gates = discover(tmp_path / "data", tmp_path / "docs")
    assert [gate.name for gate in gates] == ["cava_selfmaint_v99"]
    assert validate(gates[0]) == []
    assert consumed(gates[0]) is False


def test_validate_reports_missing_files(tmp_path):
    _gate_package(tmp_path, version=98, complete=False)
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    problems = validate(gate)
    assert "missing run_gate.py" in problems
    assert "missing reference_patch.py" in problems
    assert "missing hidden tests" in problems
    assert "missing issue text" in problems


def test_validate_refuses_consumed_gate(tmp_path):
    folder = _gate_package(tmp_path, version=97)
    (folder / "results").mkdir()
    (folder / "results" / "summary.json").write_text(
        json.dumps({"passed": 1, "total": 1}), encoding="utf-8")
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    assert consumed(gate) is True
    assert "already consumed (summary.json exists)" in validate(gate)


def test_expected_verdict_matrix():
    assert expected_verdict(False, True) == "ok"
    assert expected_verdict(True, True) == "invalid-base-passes"
    assert expected_verdict(False, False) == "invalid-reference-fails"


def test_run_gate_reads_runner_summary(tmp_path, monkeypatch):
    folder = _gate_package(tmp_path, version=96)
    runner = folder / "run_gate.py"
    runner.write_text(
        "import json, pathlib\n"
        "out = pathlib.Path(__file__).parent / 'results'\n"
        "out.mkdir(exist_ok=True)\n"
        "(out / 'summary.json').write_text(json.dumps("
        "{'passed': 1, 'total': 1, 'wall_seconds': 1.0}),"
        " encoding='utf-8')\n",
        encoding="utf-8")
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    monkeypatch.setattr(
        "research.gate_loop.ROOT", tmp_path, raising=False)
    summary = run_gate(gate, "http://fake/generate", timeout=30)
    assert summary["passed"] == 1
    assert consumed(gate) is True
