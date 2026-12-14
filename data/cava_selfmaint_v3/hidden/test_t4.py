import sys

from atomzero.sandbox import run_command


def test_fast_command_duration_ms(tmp_path):
    result = run_command(
        [sys.executable, "-c", "print('ok')"], cwd=tmp_path, timeout=20)
    assert result["timed_out"] is False
    assert isinstance(result["duration_ms"], int)
    assert result["duration_ms"] >= 0


def test_timeout_duration_ms(tmp_path):
    result = run_command(
        [sys.executable, "-c", "import time; time.sleep(5)"],
        cwd=tmp_path, timeout=1)
    assert result["timed_out"] is True
    assert isinstance(result["duration_ms"], int)
    assert result["duration_ms"] >= 900
