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


def test_validate_reports_runner_syntax_error(tmp_path):
    folder = _gate_package(tmp_path, version=93)
    (folder / "run_gate.py").write_text(
        'TASKS = ["find:if event["at"] > last_at:"]\n', encoding="utf-8")
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    problems = validate(gate)
    assert any("run_gate.py does not compile" in item for item in problems)


def test_validate_reports_reference_syntax_error(tmp_path):
    folder = _gate_package(tmp_path, version=92)
    (folder / "reference_patch.py").write_text(
        "def broken(:\n", encoding="utf-8")
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    problems = validate(gate)
    assert any("reference_patch.py does not compile" in item
               for item in problems)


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

import os
import subprocess
import textwrap


def _git(args, cwd):
    env = os.environ.copy()
    env.setdefault("GIT_AUTHOR_NAME", "gate-loop")
    env.setdefault("GIT_AUTHOR_EMAIL", "gate@example.invalid")
    env.setdefault("GIT_COMMITTER_NAME", "gate-loop")
    env.setdefault("GIT_COMMITTER_EMAIL", "gate@example.invalid")
    return subprocess.run(["git", *args], cwd=str(cwd), env=env,
                          capture_output=True, text=True)


def _make_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "m.py").write_text("def f():\n    return 0\n", encoding="utf-8")
    _git(["init", "-q"], repo)
    _git(["add", "."], repo)
    _git(["commit", "-qm", "base"], repo)
    sha = _git(["rev-parse", "HEAD"], repo).stdout.strip()
    return repo, sha


HIDDEN = textwrap.dedent('''
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from m import f

    def test_f():
        assert f() == 1
''')

FIX_PATCH = textwrap.dedent('''
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    path = Path(args.repo) / "m.py"
    path.write_text(path.read_text(encoding="utf-8").replace(
        "return 0", "return 1"), encoding="utf-8")
''')


def test_validate_behavior_runs_base_fail_reference_pass(tmp_path):
    from research.gate_loop import validate_behavior

    repo, sha = _make_repo(tmp_path)
    folder = _gate_package(tmp_path, version=95)
    (folder / "run_gate.py").write_text(
        f'BASE_COMMIT = "{sha}"\n', encoding="utf-8")
    (folder / "reference_patch.py").write_text(FIX_PATCH, encoding="utf-8")
    (folder / "hidden" / "test_t1.py").write_text(HIDDEN, encoding="utf-8")
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    report = validate_behavior(gate, repo=repo, timeout=120)
    assert report["base_passed"] is False
    assert report["reference_passed"] is True
    assert report["verdict"] == "ok"
    assert not (repo / "tmp" / "gate_loop" / gate.name).exists()


def test_validate_behavior_flags_unfixed_reference(tmp_path):
    from research.gate_loop import validate_behavior

    repo, sha = _make_repo(tmp_path)
    folder = _gate_package(tmp_path, version=94)
    (folder / "run_gate.py").write_text(
        f'BASE_COMMIT = "{sha}"\n', encoding="utf-8")
    (folder / "reference_patch.py").write_text(
        "print('noop')\n", encoding="utf-8")
    (folder / "hidden" / "test_t1.py").write_text(HIDDEN, encoding="utf-8")
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    report = validate_behavior(gate, repo=repo, timeout=120)
    assert report["base_passed"] is False
    assert report["reference_passed"] is False
    assert report["verdict"] == "invalid-reference-fails"


def test_validate_accepts_utf8_bom_runner(tmp_path):
    folder = _gate_package(tmp_path, version=91)
    body = "print('runner')\n"
    (folder / "run_gate.py").write_bytes(
        b"\xef\xbb\xbf" + body.encode("utf-8"))
    gate = discover(tmp_path / "data", tmp_path / "docs")[0]
    assert validate(gate) == []
