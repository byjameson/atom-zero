"""Hidden tests for sandbox.run_command infinite timeout validation.

Defect: run_command converts timeout with int(timeout) inside
``except (TypeError, ValueError)``. Infinite floats raise OverflowError, which
escapes instead of the documented
``ValueError("timeout must be an integer")`` and bypasses the validation
contract before any working-directory or process side effect.
"""
from __future__ import annotations

import sys

import pytest

import atomzero.sandbox as sandbox
from atomzero.sandbox import run_command


@pytest.mark.parametrize("timeout", [float("inf"), float("-inf")])
def test_infinite_timeout_raises_documented_value_error(tmp_path, timeout):
    with pytest.raises(ValueError, match="timeout must be an integer"):
        run_command([sys.executable, "-c", "pass"],
                    cwd=tmp_path, timeout=timeout)


def test_infinite_timeout_is_rejected_before_cwd_validation(tmp_path):
    missing = tmp_path / "does-not-exist"
    with pytest.raises(ValueError, match="timeout must be an integer"):
        run_command([sys.executable, "-c", "pass"],
                    cwd=missing, timeout=float("inf"))


def test_negative_infinite_timeout_is_rejected_before_cwd_validation(tmp_path):
    missing = tmp_path / "does-not-exist"
    with pytest.raises(ValueError, match="timeout must be an integer"):
        run_command([sys.executable, "-c", "pass"],
                    cwd=missing, timeout=float("-inf"))


def test_infinite_timeout_does_not_launch_a_process(tmp_path, monkeypatch):
    def fail_popen(*args, **kwargs):
        raise AssertionError("subprocess.Popen must not be called")

    monkeypatch.setattr(sandbox.subprocess, "Popen", fail_popen)
    with pytest.raises(ValueError, match="timeout must be an integer"):
        run_command([sys.executable, "-c", "pass"],
                    cwd=tmp_path, timeout=float("inf"))


def test_control_nan_and_non_numeric_timeouts_still_value_error(tmp_path):
    for timeout in (float("nan"), "not-an-int", None, object()):
        with pytest.raises(ValueError, match="timeout must be an integer"):
            run_command([sys.executable, "-c", "pass"],
                        cwd=tmp_path, timeout=timeout)


def test_control_valid_integer_timeout_still_runs_command(tmp_path):
    result = run_command([sys.executable, "-c", "print('hello')"],
                         cwd=tmp_path, timeout=30)
    assert result["returncode"] == 0
    assert result["stdout"].strip() == "hello"


def test_control_large_integer_timeout_still_runs_command(tmp_path):
    result = run_command([sys.executable, "-c", "print('ok')"],
                         cwd=tmp_path, timeout=10**9)
    assert result["returncode"] == 0
    assert result["stdout"].strip() == "ok"


def test_control_empty_command_still_rejected(tmp_path):
    with pytest.raises(ValueError, match="command must be a non-empty"):
        run_command([], cwd=tmp_path, timeout=30)


def test_control_non_directory_cwd_still_rejected(tmp_path):
    not_a_dir = tmp_path / "file.txt"
    not_a_dir.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="cwd is not a directory"):
        run_command([sys.executable, "-c", "pass"],
                    cwd=not_a_dir, timeout=30)
