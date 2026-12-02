from __future__ import annotations

import sys
from pathlib import Path

from research import agent_coding_loop

BUGGY = '''def parse_duration(text: str) -> int:
    """Parse a duration such as ``1h 30m`` into minutes."""
    hours, minutes = text.split()
    return int(hours[:-1]) * 60 + int(minutes[:-1])
'''

TEST = '''from buggy import parse_duration


def test_hours_and_minutes():
    assert parse_duration("1h 30m") == 90


def test_minutes_only():
    assert parse_duration("45m") == 45
'''


def _task(tmp_path):
    (tmp_path / "buggy.py").write_text(BUGGY, encoding="utf-8")
    (tmp_path / "test_buggy.py").write_text(TEST, encoding="utf-8")
    return agent_coding_loop.CodingTask(
        name="parse_duration",
        source_dir=tmp_path,
        target_file="buggy.py",
        test_command=[sys.executable, "-m", "pytest", "test_buggy.py", "-q"],
        prompt="fix parse_duration",
    )


def test_scripted_loop_reads_failure_and_retries(tmp_path):
    result = agent_coding_loop.run_loop(
        _task(tmp_path), agent_coding_loop.scripted_proposer,
        max_attempts=3, skill_library=tmp_path / "skills")
    assert result["success"] is True
    assert len(result["attempts"]) == 2
    assert result["attempts"][0]["passed"] is False
    assert result["attempts"][1]["passed"] is True
    skill_dir = Path(result["skill_dir"])
    assert (skill_dir / "skill.json").is_file()
    assert (skill_dir / "buggy.py").is_file()


def test_loop_stops_after_max_attempts_on_bad_proposer(tmp_path):
    def bad(task, current, last_error):
        return BUGGY

    result = agent_coding_loop.run_loop(
        _task(tmp_path), bad, max_attempts=2)
    assert result["success"] is False
    assert len(result["attempts"]) == 2
