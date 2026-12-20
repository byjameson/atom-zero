import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

import atomzero.agent_runner as agent_runner
from atomzero.agent_runner import (
    RunnerError, _packet, main, prepare, run_packet, verify)

ROOT = Path(__file__).resolve().parents[1]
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
    subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
    (repo / "a.txt").write_text("base\n", encoding="utf-8")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_dummy.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "base"], cwd=repo, check=True)
    return repo


def test_prepare_creates_isolated_worktree(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    result = prepare(PACKET, repo_root=repo, base="master",
                     worktree_root=wt, branch="agent/test")
    assert result["status"] == "prepared"
    assert Path(result["worktree"]) == wt
    assert (wt / ".agent-task.json").is_file()
    assert (wt / "a.txt").read_text(encoding="utf-8") == "base\n"


def test_prepare_requires_opt_in_packet_fields(tmp_path):
    with pytest.raises(RunnerError):
        prepare({**PACKET, "auto_start": True}, repo_root=tmp_path)
    with pytest.raises(RunnerError):
        prepare({**PACKET, "allowed_files": ["../escape"]},
                repo_root=tmp_path)


@pytest.mark.parametrize("base", [
    "-f", "--force", "--output=escape", "--", " -f ",
])
def test_prepare_rejects_option_like_base_before_worktree(tmp_path, base):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    with pytest.raises(RunnerError, match="base revision"):
        prepare(PACKET, repo_root=repo, base=base,
                worktree_root=wt, branch="agent/test")
    assert not wt.exists()


def test_prepare_rejects_missing_base_before_worktree(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    with pytest.raises(RunnerError, match="base revision"):
        prepare(PACKET, repo_root=repo, base="does-not-exist",
                worktree_root=wt, branch="agent/test")
    assert not wt.exists()


def test_prepare_requires_base_to_be_a_commit(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    with pytest.raises(RunnerError, match="base revision"):
        prepare(PACKET, repo_root=repo, base="HEAD:tests",
                worktree_root=wt, branch="agent/test")
    assert not wt.exists()


def test_prepare_uses_resolved_base_commit(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    result = prepare(PACKET, repo_root=repo, base="master",
                     worktree_root=wt, branch="agent/test")
    expected = subprocess.run(
        ["git", "rev-parse", "master"], cwd=repo, capture_output=True,
        text=True, encoding="utf-8", check=True).stdout.strip()
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=wt, capture_output=True,
        text=True, encoding="utf-8", check=True).stdout.strip()
    assert result["base_commit"] == expected
    assert head == expected


@pytest.mark.parametrize("base", ["-f", "--output=escape", "--"])
def test_verify_rejects_option_like_base(tmp_path, base):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    prepare(PACKET, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")
    with pytest.raises(RunnerError, match="base revision"):
        verify(PACKET, worktree=wt, base=base)


def test_verify_rejects_unknown_base(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    prepare(PACKET, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")
    with pytest.raises(RunnerError, match="base revision"):
        verify(PACKET, worktree=wt, base="does-not-exist")


def test_verify_resolves_base_to_commit_for_diff(tmp_path, monkeypatch):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    prepare(PACKET, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")
    (wt / "a.txt").write_text("changed\n", encoding="utf-8")
    expected = subprocess.run(
        ["git", "rev-parse", "master"], cwd=repo, capture_output=True,
        text=True, encoding="utf-8", check=True).stdout.strip()
    calls = []
    real_git = agent_runner._git

    def recording(args, cwd, timeout=120):
        calls.append(list(args))
        return real_git(args, cwd, timeout=timeout)

    monkeypatch.setattr(agent_runner, "_git", recording)
    result = verify(PACKET, worktree=wt, base="master")
    assert result["ok"] is True
    assert result["base_commit"] == expected
    diffs = [args for args in calls if args and args[0] == "diff"]
    assert diffs and diffs[0][-1] == f"{expected}...HEAD"


@pytest.mark.parametrize("check", [
    "pytest:/tmp/escape.py",
    "pytest:tests/../../escape.py",
    r"pytest:C:\temp\escape.py",
    r"pytest:\\server\share\escape.py",
    "pytest:~/escape.py",
    "shell:echo nope",
    "manual:",
])
def test_prepare_rejects_unsafe_checks_before_worktree(tmp_path, check):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    with pytest.raises(RunnerError):
        prepare({**PACKET, "checks": [check]}, repo_root=repo, base="master",
                worktree_root=wt, branch="agent/test")
    assert not wt.exists()


def test_cli_rejects_unsafe_check_before_worktree(tmp_path):
    repo = _repo(tmp_path)
    packet = tmp_path / "packet.json"
    packet.write_text(
        json.dumps({**PACKET, "checks": ["pytest:../escape.py"]}),
        encoding="utf-8")
    wt = tmp_path / "wt"
    result = subprocess.run(
        [sys.executable, "-m", "atomzero.agent_runner", "prepare",
         "--packet", str(packet), "--repo", str(repo), "--base", "master",
         "--worktree-root", str(wt), "--branch", "agent/test", "--opt-in"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        env={"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"},
        check=False)
    assert result.returncode == 2
    assert "check target" in result.stderr
    assert not wt.exists()


def _commit(wt, path, message):
    subprocess.run(["git", "add", path], cwd=wt, check=True)
    subprocess.run(["git", "commit", "-qm", message], cwd=wt, check=True)


def test_verify_scope_and_gate(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    prepare(PACKET, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")
    (wt / "a.txt").write_text("changed\n", encoding="utf-8")
    result = verify(PACKET, worktree=wt, base="master")
    assert result["ok"] is True
    assert result["changed_files"] == ["a.txt"]
    assert result["out_of_scope"] == []
    assert result["gate"]["ok"] is True


def test_verify_rejects_out_of_scope(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    prepare(PACKET, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")
    (wt / "a.txt").write_text("changed\n", encoding="utf-8")
    (wt / "extra.txt").write_text("leak\n", encoding="utf-8")
    result = verify(PACKET, worktree=wt, base="master")
    assert result["ok"] is False
    assert result["out_of_scope"] == ["extra.txt"]


def test_verify_skips_gate_when_out_of_scope(tmp_path, monkeypatch):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    prepare(PACKET, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")
    (wt / "a.txt").write_text("changed\n", encoding="utf-8")
    (wt / "extra.txt").write_text("leak\n", encoding="utf-8")

    def boom(*args, **kwargs):
        raise AssertionError("gate must not run for out-of-scope changes")

    monkeypatch.setattr("atomzero.agent_runner.evaluate_gate", boom)
    result = verify(PACKET, worktree=wt, base="master")
    assert result["status"] == "failed"
    assert result["ok"] is False
    assert result["out_of_scope"] == ["extra.txt"]
    assert result["gate"]["skipped"] is True


def test_verify_handles_path_with_spaces(tmp_path):
    repo = _repo(tmp_path)
    (repo / "space name.txt").write_text("base\n", encoding="utf-8")
    _commit(repo, "space name.txt", "add spaced file")
    wt = tmp_path / "wt"
    packet = {**PACKET, "allowed_files": ["space name.txt"]}
    prepare(packet, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")
    (wt / "space name.txt").write_text("changed\n", encoding="utf-8")
    result = verify(packet, worktree=wt, base="master")
    assert result["ok"] is True
    assert result["changed_files"] == ["space name.txt"]
    assert result["out_of_scope"] == []


def test_verify_expands_new_file_in_new_directory(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    packet = {**PACKET, "allowed_files": ["new dir/new file.txt"]}
    prepare(packet, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")
    (wt / "new dir").mkdir()
    (wt / "new dir" / "new file.txt").write_text("new\n", encoding="utf-8")
    result = verify(packet, worktree=wt, base="master")
    assert result["ok"] is True
    assert result["changed_files"] == ["new dir/new file.txt"]
    assert result["out_of_scope"] == []


def test_verify_tracks_both_sides_of_rename(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    packet = {**PACKET, "allowed_files": ["a.txt", "renamed a.txt"]}
    prepare(packet, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")
    subprocess.run(["git", "mv", "a.txt", "renamed a.txt"], cwd=wt, check=True)
    result = verify(packet, worktree=wt, base="master")
    assert result["ok"] is True
    assert result["changed_files"] == ["a.txt", "renamed a.txt"]
    assert result["out_of_scope"] == []


def test_verify_tracks_both_sides_of_committed_rename(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    packet = {**PACKET, "allowed_files": ["a.txt", "renamed a.txt"]}
    prepare(packet, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")
    subprocess.run(["git", "mv", "a.txt", "renamed a.txt"], cwd=wt, check=True)
    _commit(wt, "renamed a.txt", "rename")
    result = verify(packet, worktree=wt, base="master")
    assert result["ok"] is True
    assert result["changed_files"] == ["a.txt", "renamed a.txt"]
    assert result["out_of_scope"] == []


def test_verify_includes_committed_allowed_change(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    prepare(PACKET, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")
    (wt / "a.txt").write_text("committed\n", encoding="utf-8")
    _commit(wt, "a.txt", "allowed change")
    result = verify(PACKET, worktree=wt, base="master")
    assert result["ok"] is True
    assert result["changed_files"] == ["a.txt"]
    assert result["out_of_scope"] == []


def test_verify_rejects_committed_out_of_scope(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    prepare(PACKET, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")
    (wt / "extra.txt").write_text("leak\n", encoding="utf-8")
    _commit(wt, "extra.txt", "out of scope")
    result = verify(PACKET, worktree=wt, base="master")
    assert result["ok"] is False
    assert result["out_of_scope"] == ["extra.txt"]


def test_verify_propagates_unexpected_gate_error(tmp_path, monkeypatch):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    prepare(PACKET, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")

    def boom(*args, **kwargs):
        raise KeyError("unexpected")

    monkeypatch.setattr("atomzero.agent_runner.evaluate_gate", boom)
    with pytest.raises(KeyError):
        verify(PACKET, worktree=wt, base="master")


def test_verify_reports_expected_gate_error(tmp_path, monkeypatch):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    prepare(PACKET, repo_root=repo, base="master",
            worktree_root=wt, branch="agent/test")

    def boom(*args, **kwargs):
        raise OSError("gate unavailable")

    monkeypatch.setattr("atomzero.agent_runner.evaluate_gate", boom)
    result = verify(PACKET, worktree=wt, base="master")
    assert result["ok"] is False
    assert result["gate"]["ok"] is False
    assert "OSError" in result["gate"]["error"]


def test_run_packet_requires_opt_in(tmp_path):
    with pytest.raises(RunnerError):
        run_packet(PACKET, opt_in=False, repo_root=tmp_path)


def test_run_packet_with_stub_runner(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    command = [sys.executable, "-c", "open('a.txt','w').write('stub\\n')"]
    result = run_packet(
        PACKET, opt_in=True, repo_root=repo, runner_command=command,
        base="master", worktree_root=wt, branch="agent/test")
    expected = subprocess.run(
        ["git", "rev-parse", "master"], cwd=repo, capture_output=True,
        text=True, encoding="utf-8", check=True).stdout.strip()
    assert result["ok"] is True
    assert result["runner_returncode"] == 0
    assert result["base_commit"] == expected
    assert (wt / "a.txt").read_text(encoding="utf-8") == "stub\n"


def test_run_packet_pins_prepared_base_commit(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    before = subprocess.run(
        ["git", "rev-parse", "master"], cwd=repo, capture_output=True,
        text=True, encoding="utf-8", check=True).stdout.strip()
    script = (
        "import subprocess\n"
        f"subprocess.run(['git', '-C', {str(repo)!r}, 'commit', "
        "'--allow-empty', '-m', 'advance'], check=True)\n"
        "open('a.txt', 'w').write('stub\\n')\n")
    result = run_packet(
        PACKET, opt_in=True, repo_root=repo,
        runner_command=[sys.executable, "-c", script],
        base="master", worktree_root=wt, branch="agent/test")
    after = subprocess.run(
        ["git", "rev-parse", "master"], cwd=repo, capture_output=True,
        text=True, encoding="utf-8", check=True).stdout.strip()
    assert result["ok"] is True
    assert before != after
    assert result["base_commit"] == before


def test_run_packet_timeout_is_a_controlled_failure(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    command = [sys.executable, "-c", "import time; time.sleep(5)"]
    result = run_packet(
        PACKET, opt_in=True, repo_root=repo, runner_command=command,
        base="master", worktree_root=wt, branch="agent/test", timeout=1)
    assert result["status"] == "runner_timeout"
    assert result["runner_returncode"] is None
    assert "timed out after 1s" in result["runner_output"]


def test_cli_prepare_requires_opt_in(tmp_path):
    repo = _repo(tmp_path)
    packet = tmp_path / "packet.json"
    packet.write_text(json.dumps(PACKET), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "atomzero.agent_runner", "prepare",
         "--packet", str(packet), "--repo", str(repo), "--base", "master"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        env={"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"},
        check=False)
    assert result.returncode == 2
    assert "opt-in" in result.stderr


def test_cli_parses_repeatable_runner_args(tmp_path, monkeypatch):
    packet = tmp_path / "packet.json"
    packet.write_text(json.dumps(PACKET), encoding="utf-8")
    captured = {}

    def fake_run_packet(packet, **kwargs):
        captured["packet"] = packet
        captured.update(kwargs)
        return {"status": "prepared"}

    monkeypatch.setattr("atomzero.agent_runner.run_packet", fake_run_packet)
    code = main([
        "run", "--packet", str(packet), "--repo", str(tmp_path), "--opt-in",
        "--runner", "opencode", "--runner-arg", "run",
        "--runner-arg=--dir", "--runner-arg={worktree}",
        "--runner-arg=implement",
    ])
    assert code == 0
    assert captured["runner_command"] == [
        "opencode", "run", "--dir", "{worktree}", "implement"]


def test_run_packet_rejects_an_empty_runner_list(tmp_path):
    repo = _repo(tmp_path)
    with pytest.raises(RunnerError):
        run_packet(PACKET, opt_in=True, repo_root=repo, runner_command=[],
                   base="master", worktree_root=tmp_path / "wt",
                   branch="agent/test")


def test_run_packet_keeps_literal_braces_in_runner_arguments(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    command = [sys.executable, "-c",
               "import sys; open('args.txt', 'w').write(sys.argv[1])",
               "print({'x': 1})"]
    result = run_packet(
        PACKET, opt_in=True, repo_root=repo, runner_command=command,
        base="master", worktree_root=wt, branch="agent/test")
    assert result["runner_returncode"] == 0
    assert (wt / "args.txt").read_text(encoding="utf-8") == "print({'x': 1})"


def test_verify_detects_a_reset_to_base(tmp_path):
    repo = _repo(tmp_path)
    (repo / "guard.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "guard"], cwd=repo, check=True)
    wt = tmp_path / "wt"
    prepare(PACKET, repo_root=repo, base="master", worktree_root=wt,
            branch="agent/test")
    subprocess.run(["git", "reset", "--hard", "HEAD~1"], cwd=wt, check=True,
                   capture_output=True)
    result = verify(PACKET, worktree=wt, base="master")
    assert result["ok"] is False
    assert "guard.py" in result["out_of_scope"]


def test_prepare_failure_does_not_leave_a_worktree(tmp_path):
    repo = _repo(tmp_path)
    wt = tmp_path / "wt"
    with pytest.raises(TypeError):
        prepare({**PACKET, "allowed_files": [Path("a.txt")]},
                repo_root=repo, base="master", worktree_root=wt,
                branch="agent/test")
    assert not wt.exists()
    retry = prepare(PACKET, repo_root=repo, base="master",
                    worktree_root=wt, branch="agent/test")
    assert retry["status"] == "prepared"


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


@pytest.mark.parametrize("value", ["", "   ", "~/escape"])
def test_packet_rejects_empty_blank_and_tilde_allowed_files(value):
    with pytest.raises(RunnerError, match="allowed file"):
        _packet({**PACKET, "allowed_files": [value]})


def test_prepare_rejects_bad_allowed_file_before_repo_or_worktree(tmp_path):
    worktree = tmp_path / "wt"
    with pytest.raises(RunnerError, match="allowed file"):
        prepare(
            {**PACKET, "allowed_files": [""]},
            repo_root=tmp_path,
            base="master",
            worktree_root=worktree,
            branch="agent/test",
        )
    assert not worktree.exists()


def test_cli_prepare_reports_bad_allowed_file(tmp_path, capsys):
    packet = tmp_path / "packet.json"
    packet.write_text(
        json.dumps({**PACKET, "allowed_files": [""]}), encoding="utf-8")
    code = main([
        "prepare", "--packet", str(packet), "--repo", str(tmp_path),
        "--opt-in",
    ])
    captured = capsys.readouterr()
    assert code == 2
    assert "allowed file" in captured.err


def test_valid_allowed_files_and_parent_escape_control():
    packet = _packet({
        **PACKET,
        "allowed_files": ["space name.txt", "dir/file.py"],
    })
    assert packet["allowed_files"] == ["space name.txt", "dir/file.py"]
    with pytest.raises(RunnerError, match="allowed file"):
        _packet({**PACKET, "allowed_files": ["../escape.py"]})
