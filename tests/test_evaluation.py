import io
import json
import os
import subprocess
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from atomzero import evaluation
from atomzero.evaluation import (
    archive_report,
    load_archive,
    verify_archive,
    write_archive,
)


def test_parse_check():
    assert evaluation.parse_check("pytest:tests/test_claims.py") == {
        "name": "tests/test_claims.py", "kind": "pytest",
        "target": "tests/test_claims.py"}


def test_parse_check_rejects_bad_values():
    with pytest.raises(ValueError):
        evaluation.parse_check("pytest")
    with pytest.raises(ValueError):
        evaluation.parse_check("shell:dir")
    with pytest.raises(ValueError):
        evaluation.parse_check("pytest:")


def test_run_check_pytest_command(monkeypatch):
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return SimpleNamespace(returncode=0, stdout="12 passed", stderr="")

    monkeypatch.setattr(evaluation.subprocess, "run", fake_run)
    result = evaluation.run_check(
        {"name": "claims", "kind": "pytest", "target": "tests/test_claims.py"})
    assert result["ok"] is True
    assert result["status"] == "pass"
    assert captured["command"][:3] == [
        evaluation.sys.executable, "-m", "pytest"]
    assert str(
        evaluation.ROOT / "tests" / "test_claims.py") in captured["command"]


def test_run_check_project_root_resolves_pytest_target(monkeypatch, tmp_path):
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["cwd"] = kwargs["cwd"]
        captured["env"] = kwargs["env"]
        return SimpleNamespace(returncode=0, stdout="ok", stderr="")

    monkeypatch.setattr(evaluation.subprocess, "run", fake_run)
    evaluation.run_check(
        {"name": "dummy", "kind": "pytest", "target": "tests/test_dummy.py"},
        project_root=tmp_path)
    assert captured["cwd"] == str(tmp_path)
    assert str(tmp_path / "tests" / "test_dummy.py") in captured["command"]
    assert captured["env"]["PYTHONPATH"].split(os.pathsep)[0] == str(
        tmp_path / "src")


def test_run_check_aisc_uses_cwd(monkeypatch, tmp_path):
    captured = {}

    def fake_run(command, **kwargs):
        captured["cwd"] = kwargs["cwd"]
        captured["command"] = command
        return SimpleNamespace(returncode=1, stdout="", stderr="FAIL")

    monkeypatch.setattr(evaluation.subprocess, "run", fake_run)
    result = evaluation.run_check(
        {"name": "spec", "kind": "aisc",
         "target": "docs/aisc/atomzero-claims.toml"},
        aisc_path=str(tmp_path))
    assert result["ok"] is False
    assert captured["cwd"] == str(tmp_path)
    assert "aisc" in captured["command"]


def test_manual_check_is_not_auto_passed():
    result = evaluation.run_check(
        {"name": "review", "kind": "manual", "target": ""})
    assert result["ok"] is False
    assert result["status"] == "manual_required"


def test_evaluate_gate_all_pass(monkeypatch):
    monkeypatch.setattr(
        evaluation.subprocess, "run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout="ok", stderr=""))
    report = evaluation.evaluate_gate([
        {"name": "a", "kind": "pytest", "target": "tests/test_a.py"},
        {"name": "b", "kind": "pytest", "target": "tests/test_b.py"},
    ])
    assert report["ok"] is True
    assert report["summary"]["passed"] == 2
    assert report["auto_apply"] is False
    assert report["weights_changed"] is False


def test_evaluate_gate_one_failure(monkeypatch):
    responses = iter([
        SimpleNamespace(returncode=0, stdout="ok", stderr=""),
        SimpleNamespace(returncode=1, stdout="1 failed", stderr=""),
    ])
    monkeypatch.setattr(
        evaluation.subprocess, "run", lambda *a, **k: next(responses))
    report = evaluation.evaluate_gate([
        {"name": "a", "kind": "pytest", "target": "tests/test_a.py"},
        {"name": "b", "kind": "pytest", "target": "tests/test_b.py"},
    ])
    assert report["ok"] is False
    assert report["summary"]["failed"] == 1
    assert "1 failed" in report["checks"][1]["output"]


def test_evaluate_gate_timeout(monkeypatch):
    def fake_run(*args, **kwargs):
        raise subprocess.TimeoutExpired("pytest", 1)

    monkeypatch.setattr(evaluation.subprocess, "run", fake_run)
    report = evaluation.evaluate_gate(
        [{"name": "slow", "kind": "pytest", "target": "tests/test_slow.py"}],
        timeout=1)
    assert report["ok"] is False
    assert report["checks"][0]["status"] == "timeout"


def test_evaluate_gate_rejects_empty():
    with pytest.raises(ValueError):
        evaluation.evaluate_gate([])


def test_archive_report_is_content_free_and_deterministic():
    report = {
        "ok": True,
        "summary": {"total": 1, "passed": 1, "failed": 0,
                    "manual_required": 0},
        "method": "allowlisted_evaluation_gate_v1",
        "checks": [{
            "name": "claims", "kind": "pytest",
            "target": "tests/test_claims.py", "ok": True,
            "status": "pass", "duration_ms": 10,
            "output": "private test output",
        }],
    }
    first = archive_report(report)
    second = archive_report(report)
    assert first["gate_id"] == second["gate_id"]
    assert "private test output" not in json.dumps(first)
    assert first["checks"][0]["name"] == "claims"
    assert verify_archive([first])["ok"] is True


def test_archive_rejects_content_key():
    entry = archive_report({
        "ok": True,
        "summary": {"total": 1, "passed": 1, "failed": 0},
        "method": "gate",
        "checks": [{"name": "a", "kind": "pytest", "ok": True,
                    "status": "pass", "duration_ms": 1}],
    })
    entry["output"] = "leak"
    assert verify_archive([entry])["ok"] is False


def test_archive_round_trip(tmp_path):
    entry = archive_report({
        "ok": False,
        "summary": {"total": 1, "passed": 0, "failed": 1},
        "method": "gate",
        "checks": [{"name": "a", "kind": "pytest", "ok": False,
                    "status": "fail", "duration_ms": 2}],
    })
    path = tmp_path / "gates.jsonl"
    write_archive(path, [entry])
    assert load_archive(path) == [entry]


def test_cli_archive(monkeypatch, tmp_path):
    monkeypatch.setattr(
        evaluation.subprocess, "run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout="ok", stderr=""))
    path = tmp_path / "gates.jsonl"
    output = io.StringIO()
    with redirect_stdout(output):
        code = evaluation.main([
            "--check", "pytest:tests/test_claims.py",
            "--archive", str(path), "--json"])
    assert code == 0
    assert load_archive(path)
    assert "gate_id" in json.loads(output.getvalue())


def test_cli_json(monkeypatch):
    monkeypatch.setattr(
        evaluation.subprocess, "run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout="ok", stderr=""))
    output = io.StringIO()
    with redirect_stdout(output):
        code = evaluation.main([
            "--check", "pytest:tests/test_claims.py", "--json"])
    assert code == 0
    data = json.loads(output.getvalue())
    assert data["ok"] is True


def test_cli_invalid_exit_two():
    assert evaluation.main(["--check", "bogus:x"]) == 2


def test_load_archive_expands_the_home_prefix(tmp_path, monkeypatch):
    from atomzero.evaluation import load_archive

    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "gates.jsonl").write_text('{"version": 1}' + chr(10),
                                          encoding="utf-8")
    assert load_archive("~/gates.jsonl") == [{"version": 1}]


def test_stdout_and_stderr_are_not_glued(monkeypatch):
    import atomzero.evaluation as ev

    class Done:
        returncode = 1
        stdout = "FAILED test_x"
        stderr = "Traceback line"

    monkeypatch.setattr(ev.subprocess, "run", lambda *a, **k: Done())
    output = ev.run_check({"kind": "pytest", "target": "tests/test_x.py"})["output"]
    assert output.splitlines() == ["FAILED test_x", "Traceback line"]


def test_the_check_kind_is_case_insensitive():
    import sys

    from atomzero.evaluation import _command

    command, _root = _command(
        {"kind": "PYTEST", "target": "tests/test_priority.py"}, "")
    assert command[:3] == [sys.executable, "-m", "pytest"]


def test_archive_counts_are_derived_from_the_checks():
    from atomzero.evaluation import archive_report

    entry = archive_report({"ok": True, "method": "m", "checks": [
        {"name": "a", "ok": True}, {"name": "b", "ok": False}]})
    assert (entry["total"], entry["passed"], entry["failed"]) == (2, 1, 1)


"""Hidden tests for evaluation.archive_report boolean ok validation."""

import pytest

from atomzero.evaluation import archive_report


def _v223_report(*, ok=True, check_ok=True, include_check_ok=True):
    check = {"name": "a", "kind": "pytest", "status": "pass",
             "duration_ms": 1}
    if include_check_ok:
        check["ok"] = check_ok
    return {
        "ok": ok,
        "summary": {"total": 1, "passed": 1, "failed": 0},
        "method": "gate",
        "checks": [check],
    }


@pytest.mark.parametrize("bad_ok", ["false", "true", 1, 0, None])
def test_archive_report_rejects_non_boolean_report_ok(bad_ok):
    with pytest.raises(ValueError):
        archive_report(_v223_report(ok=bad_ok), now="2026-11-23T12:00:00Z")


@pytest.mark.parametrize("bad_ok", ["false", 1, 0, None])
def test_archive_report_rejects_non_boolean_check_ok(bad_ok):
    with pytest.raises(ValueError):
        archive_report(
            _v223_report(check_ok=bad_ok), now="2026-11-23T12:00:00Z")


def test_control_valid_boolean_report_and_checks_unchanged():
    entry = archive_report(_v223_report(ok=False, check_ok=False),
                           now="2026-11-23T12:00:00Z")
    assert entry["ok"] is False
    assert entry["checks"][0]["ok"] is False
    assert entry["total"] == 1
    assert entry["passed"] == 1 and entry["failed"] == 0
    assert entry["at"] == "2026-11-23T12:00:00Z"


def test_control_missing_ok_fields_default_to_false():
    report = {
        "method": "gate",
        "checks": [{"name": "a", "kind": "manual", "status": "pass"}],
    }
    entry = archive_report(report, now="2026-11-23T12:00:00Z")
    assert entry["ok"] is False
    assert entry["checks"][0]["ok"] is False


def test_control_counts_still_derived_from_checks():
    entry = archive_report({
        "ok": True,
        "method": "m",
        "checks": [{"name": "a", "ok": True}, {"name": "b", "ok": False}],
    }, now="2026-11-23T12:00:00Z")
    assert (entry["total"], entry["passed"], entry["failed"]) == (2, 1, 1)


def test_control_private_output_fields_are_stripped():
    entry = archive_report({
        "ok": True,
        "method": "m",
        "checks": [{"name": "a", "ok": True, "status": "pass",
                    "output": "private test output"}],
    }, now="2026-11-23T12:00:00Z")
    assert "private test output" not in str(entry)
    assert set(entry["checks"][0]) == {
        "name", "kind", "status", "ok", "duration_ms"}
