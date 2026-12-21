"""Hidden tests for sandbox.run_tests temp HOME cleanup."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import pytest

from atomzero import sandbox
from atomzero.sandbox import run_tests


@pytest.fixture
def home_spy(tmp_path, monkeypatch):
    root = tmp_path / "default-homes"
    root.mkdir()
    created: list[Path] = []

    def fake_mkdtemp(*args, **kwargs):
        target = root / f"atomzero-sandbox-home-{len(created)}"
        target.mkdir()
        created.append(target)
        return str(target)

    monkeypatch.setattr(sandbox.tempfile, "mkdtemp", fake_mkdtemp)
    return created


def test_run_tests_removes_default_temp_home_after_success(home_spy, tmp_path):
    result = run_tests(
        tmp_path,
        command=[sys.executable, "-c",
                 "import os; print('2 passed in 0.01s'); "
                 "print(os.environ.get('HOME', ''))"],
        timeout=30)
    assert result["ok"] is True
    assert result["tests_passed"] == 2
    assert len(home_spy) == 1
    seen = Path(result["stdout_tail"].strip().splitlines()[-1])
    assert seen == home_spy[0]
    assert not home_spy[0].exists()


def test_run_tests_removes_default_temp_home_after_failed_command(
        home_spy, tmp_path):
    result = run_tests(
        tmp_path,
        command=[sys.executable, "-c",
                 "import os; print('1 failed, 1 passed in 0.01s'); "
                 "print(os.environ.get('HOME', '')); raise SystemExit(1)"],
        timeout=30)
    assert result["ok"] is False
    assert result["tests_passed"] == 1
    assert result["tests_failed"] == 1
    assert len(home_spy) == 1
    assert not home_spy[0].exists()


def test_run_tests_removes_default_temp_home_after_timeout(home_spy, tmp_path):
    result = run_tests(
        tmp_path,
        command=[sys.executable, "-c", "import time; time.sleep(3)"],
        timeout=1)
    assert result["timed_out"] is True
    assert result["ok"] is False
    assert len(home_spy) == 1
    assert not home_spy[0].exists()


def test_run_tests_missing_worktree_leaves_no_temp_home(home_spy, tmp_path):
    with pytest.raises(ValueError, match="cwd is not a directory"):
        run_tests(
            tmp_path / "missing",
            command=[sys.executable, "-c", "pass"],
            timeout=10)
    assert home_spy == []


def test_control_explicit_env_is_passed_without_default_home(
        home_spy, tmp_path):
    env = {**os.environ, "ATOMZERO_AUDIT_MARK": "kept"}
    result = run_tests(
        tmp_path,
        command=[sys.executable, "-c",
                 "import os; print('1 passed in 0.01s'); "
                 "print(os.environ.get('ATOMZERO_AUDIT_MARK', ''))"],
        timeout=30, env=env)
    assert result["ok"] is True
    assert result["tests_passed"] == 1
    assert "kept" in result["stdout_tail"]
    assert home_spy == []


def test_control_default_env_reports_summary_and_backend(home_spy, tmp_path):
    result = run_tests(
        tmp_path,
        command=[sys.executable, "-c",
                 "print('3 passed, 1 warning in 0.02s')"],
        timeout=30)
    assert result["ok"] is True
    assert result["tests_passed"] == 3
    assert result["tests_failed"] == 0
    assert result["timed_out"] is False
    assert result["backend"] == "worktree"
    assert result["os_vm"] is False
    assert result["network_isolated"] is False
    assert "stdout_tail" in result and "stderr_tail" in result


def test_control_empty_command_raises_value_error(home_spy, tmp_path):
    with pytest.raises(ValueError, match="command must be a non-empty"):
        run_tests(tmp_path, command=[], timeout=10)


def test_control_temp_home_exists_during_command(home_spy, tmp_path):
    code = (
        "import os, sys; "
        "sys.exit(0 if os.path.isdir(os.environ.get('HOME', '')) else 2); "
        "print('1 passed in 0.01s')"
    )
    # Use a conditional print path that still reports one passing test.
    command = [sys.executable, "-c",
               "import os, sys; print('1 passed in 0.01s'); "
               "raise SystemExit(0 if os.path.isdir(os.environ.get('HOME', '')) "
               "else 2)"]
    result = run_tests(tmp_path, command=command, timeout=30)
    assert result["ok"] is True


def test_control_sanitized_env_creates_caller_owned_home(home_spy, tmp_path):
    env = sandbox.sanitized_env(tmp_path, base={"PATH": "p"})
    assert len(home_spy) == 1
    assert env["HOME"] == str(home_spy[0])
    assert home_spy[0].is_dir()
    shutil.rmtree(home_spy[0], ignore_errors=True)
