import subprocess
import sys
from pathlib import Path

import pytest

from atomzero.agent_runner import RunnerError, run_packet

PACKET = {
    "packet_version": 1,
    "role": "Implementer",
    "action_id": "imp-01-test",
    "kind": "test",
    "title": "Test action",
    "goal": "Apply an allowed test change.",
    "acceptance": "run the gate",
    "allowed_files": ["a.txt"],
    "checks": ["pytest:tests/test_dummy.py"],
    "constraints": ["stay in scope"],
    "requires_human": True,
    "auto_start": False,
    "handoff": "external_agent_harness_only",
    "weights_changed": False,
    "method": "deterministic_agent_task_packet_v1",
}


def _repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"],
                   cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"],
                   cwd=repo, check=True)
    (repo / "a.txt").write_text("base\n", encoding="utf-8")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_dummy.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "base"], cwd=repo, check=True)
    return repo


def test_empty_runner_is_rejected_without_creating_a_worktree(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    with pytest.raises(RunnerError, match="runner command is empty"):
        run_packet(PACKET, opt_in=True, repo_root=repo, runner_command=[],
                   base="master", worktree_root=wt, branch="agent/test")
    assert not wt.exists()
    branches = subprocess.run(
        ["git", "branch", "--list", "agent/test"], cwd=repo,
        capture_output=True, text=True, check=True).stdout.strip()
    assert branches == ""
    result = run_packet(
        PACKET, opt_in=True, repo_root=repo,
        runner_command=[sys.executable, "-c",
                        "open('a.txt','w').write('ok\\n')"],
        base="master", worktree_root=wt, branch="agent/test")
    assert result["ok"] is True


def test_run_packet_rejects_missing_opt_in_before_worktree(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    with pytest.raises(RunnerError, match="opt-in"):
        run_packet(PACKET, opt_in=False, repo_root=repo,
                   runner_command=[], base="master",
                   worktree_root=wt, branch="agent/test")
    assert not wt.exists()
