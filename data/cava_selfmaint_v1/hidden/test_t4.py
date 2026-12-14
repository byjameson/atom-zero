import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO))

from atomzero.sandbox import run_tests
from research.structured_controller import ToolSession


def test_fast_command_reports_duration(tmp_path):
    result = run_tests(
        tmp_path,
        command=[sys.executable, "-c", "print('ok')"],
        timeout=20,
    )
    assert result["timed_out"] is False
    assert isinstance(result["duration_seconds"], float)
    assert result["duration_seconds"] >= 0


def test_timeout_reports_flag_and_duration(tmp_path):
    result = run_tests(
        tmp_path,
        command=[sys.executable, "-c", "import time; time.sleep(5)"],
        timeout=1,
    )
    assert result["timed_out"] is True
    assert isinstance(result["duration_seconds"], float)
    assert result["duration_seconds"] >= 1


def test_tool_session_propagates_timing(tmp_path):
    (tmp_path / "test_ok.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8")
    session = ToolSession(tmp_path)
    result = session.run_tests("python -m pytest test_ok.py -q")
    assert result["passed"] is True
    assert result["timed_out"] is False
    assert isinstance(result["duration_seconds"], float)
    assert result["duration_seconds"] >= 0
