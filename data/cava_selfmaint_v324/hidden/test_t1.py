"""Hidden tests for evaluation._command project-root containment.

Defect: pytest/aisc targets are joined to project_root without a containment
check, so a target such as "../escape.py" or an absolute path outside
project_root runs a test/spec file outside the allowlisted project tree.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from atomzero import evaluation
from atomzero.evaluation import _command, evaluate_gate, main, run_check


def test_pytest_parent_traversal_rejected(tmp_path):
    with pytest.raises(ValueError):
        _command({"kind": "pytest", "target": "../escape.py"}, "", tmp_path)


def test_pytest_nested_traversal_rejected(tmp_path):
    with pytest.raises(ValueError):
        _command({"kind": "pytest", "target": "tests/../../escape.py"},
                 "", tmp_path)


def test_pytest_absolute_outside_rejected(tmp_path):
    outside = tmp_path.parent / "outside_test.py"
    with pytest.raises(ValueError):
        _command({"kind": "pytest", "target": str(outside)}, "", tmp_path)


def test_aisc_parent_traversal_rejected(tmp_path):
    with pytest.raises(ValueError):
        _command({"kind": "aisc", "target": "../escape.toml"}, "", tmp_path)


def test_aisc_absolute_outside_rejected(tmp_path):
    outside = tmp_path.parent / "escape.toml"
    with pytest.raises(ValueError):
        _command({"kind": "aisc", "target": str(outside)}, "", tmp_path)


def test_run_check_rejects_traversal_before_subprocess(tmp_path, monkeypatch):
    def fail_run(*args, **kwargs):
        raise AssertionError("subprocess must not run for escaping target")

    monkeypatch.setattr(evaluation.subprocess, "run", fail_run)
    with pytest.raises(ValueError):
        run_check({"kind": "pytest", "target": "../escape.py"},
                  project_root=tmp_path)


def test_evaluate_gate_rejects_traversal_before_subprocess(
        tmp_path, monkeypatch):
    def fail_run(*args, **kwargs):
        raise AssertionError("subprocess must not run for escaping target")

    monkeypatch.setattr(evaluation.subprocess, "run", fail_run)
    with pytest.raises(ValueError):
        evaluate_gate([{"kind": "pytest", "target": "../escape.py"}],
                      project_root=tmp_path)


def test_evaluate_gate_rejects_aisc_escape(tmp_path, monkeypatch):
    def fail_run(*args, **kwargs):
        raise AssertionError("subprocess must not run for escaping target")

    monkeypatch.setattr(evaluation.subprocess, "run", fail_run)
    with pytest.raises(ValueError):
        evaluate_gate([{"kind": "aisc", "target": "../escape.toml"}],
                      project_root=tmp_path)


def test_cli_returns_input_error_for_escape(monkeypatch, capsys):
    def fail_run(*args, **kwargs):
        raise AssertionError("subprocess must not run for escaping target")

    monkeypatch.setattr(evaluation.subprocess, "run", fail_run)
    code = main(["--check", "pytest:../escape.py", "--json"])
    assert code == 2
    assert "input error" in capsys.readouterr().err


def test_control_relative_inside_pytest_accepted(tmp_path):
    command, cwd = _command(
        {"kind": "pytest", "target": "tests/test_ok.py"}, "", tmp_path)
    assert cwd == tmp_path.resolve()
    assert command[:3] == [evaluation.sys.executable, "-m", "pytest"]
    assert str((tmp_path / "tests" / "test_ok.py").resolve()) in command


def test_control_absolute_inside_pytest_accepted(tmp_path):
    target = tmp_path / "tests" / "test_ok.py"
    command, _ = _command(
        {"kind": "pytest", "target": str(target)}, "", tmp_path)
    assert str(target.resolve()) in command


def test_control_relative_inside_aisc_accepted(tmp_path):
    command, cwd = _command(
        {"kind": "aisc", "target": "docs/spec.toml"}, str(tmp_path), tmp_path)
    assert cwd == tmp_path.resolve()
    assert "--strict" in command
    assert str((tmp_path / "docs" / "spec.toml").resolve()) in command


def test_control_absolute_inside_aisc_accepted(tmp_path):
    target = tmp_path / "docs" / "spec.toml"
    command, _ = _command(
        {"kind": "aisc", "target": str(target)}, "", tmp_path)
    assert str(target.resolve()) in command


def test_control_manual_has_no_command(tmp_path):
    with pytest.raises(ValueError):
        _command({"kind": "manual", "target": ""}, "", tmp_path)
    result = run_check({"kind": "manual", "target": ""},
                       project_root=tmp_path)
    assert result["ok"] is False
    assert result["status"] == "manual_required"


def test_control_inside_run_check_and_gate_pass(tmp_path, monkeypatch):
    seen = {}

    def fake_run(command, **kwargs):
        seen["command"] = command
        seen["cwd"] = kwargs["cwd"]
        return SimpleNamespace(returncode=0, stdout="ok", stderr="")

    monkeypatch.setattr(evaluation.subprocess, "run", fake_run)
    result = run_check(
        {"name": "a", "kind": "pytest", "target": "tests/test_ok.py"},
        project_root=tmp_path)
    assert result["ok"] is True
    assert seen["cwd"] == str(tmp_path.resolve())
    report = evaluate_gate(
        [{"name": "a", "kind": "pytest", "target": "tests/test_ok.py"}],
        project_root=tmp_path)
    assert report["ok"] is True
