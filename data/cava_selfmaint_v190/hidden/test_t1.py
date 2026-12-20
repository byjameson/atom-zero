"""Hidden tests for agent_runner packet allowed_files validation."""
import json

import pytest

from atomzero.agent_runner import (
    RunnerError,
    _packet,
    main,
    prepare,
)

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
