from __future__ import annotations

from pathlib import Path

from research import agent_coding_loop


def _task():
    return agent_coding_loop.CodingTask(
        name="parse_duration",
        source_dir=agent_coding_loop.DEMO,
        target_file="buggy.py",
        test_command=["python", "-m", "pytest", "test_buggy.py", "-q"],
        prompt="fix parse_duration",
    )


def test_scripted_loop_reads_failure_and_retries():
    result = agent_coding_loop.run_loop(
        _task(), agent_coding_loop.scripted_proposer, max_attempts=3)
    assert result["success"] is True
    assert len(result["attempts"]) == 2
    assert result["attempts"][0]["passed"] is False
    assert result["attempts"][1]["passed"] is True


def test_loop_stops_after_max_attempts_on_bad_proposer():
    def bad(task, current, last_error):
        return Path(agent_coding_loop.DEMO / "buggy.py").read_text(
            encoding="utf-8")

    result = agent_coding_loop.run_loop(
        _task(), bad, max_attempts=2)
    assert result["success"] is False
    assert len(result["attempts"]) == 2
