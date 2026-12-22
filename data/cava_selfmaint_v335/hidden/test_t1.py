"""Hidden tests for agent_runner._repository_relative Windows path aliases.

Defect: agent_runner's copy of _repository_relative only rejected empty/./..
and leading ~ segments. Windows alternate-data-stream colon syntax
(a.py:stream, a.py::$DATA), components with trailing dots/spaces
(src/foo /a.py, src/a.py.), empty path segments and control characters were
accepted in packet allowed_files and check targets.
"""
from __future__ import annotations

import pytest

from atomzero.agent_runner import RunnerError, _packet, prepare


def _packet_dict(**overrides):
    packet = {
        "packet_version": 1,
        "action_id": "imp-01-test",
        "kind": "test",
        "allowed_files": ["a.txt"],
        "checks": ["manual:review"],
        "requires_human": True,
        "auto_start": False,
        "handoff": "external_agent_harness_only",
    }
    packet.update(overrides)
    return packet


def _validate(**overrides):
    return _packet(_packet_dict(**overrides))


@pytest.mark.parametrize("bad", [
    "a.txt::$DATA",
    "src/a.py:Zone.Identifier",
])
def test_allowed_file_rejects_windows_ads_colon_path(bad):
    with pytest.raises(RunnerError):
        _validate(allowed_files=[bad])


@pytest.mark.parametrize("bad", [
    "src/foo /a.py",
    "src/a.py.",
])
def test_allowed_file_rejects_trailing_dot_or_space_segment(bad):
    with pytest.raises(RunnerError):
        _validate(allowed_files=[bad])


@pytest.mark.parametrize("bad", [
    "src//a.py",
    "src/./a.py",
])
def test_allowed_file_rejects_empty_or_dot_segment(bad):
    with pytest.raises(RunnerError):
        _validate(allowed_files=[bad])


def test_allowed_file_rejects_control_characters():
    with pytest.raises(RunnerError):
        _validate(allowed_files=["src/a.py\nb.py"])


def test_check_target_rejects_windows_ads_colon_path():
    with pytest.raises(RunnerError):
        _validate(checks=["pytest:tests/test_claims.py:stream"])


def test_prepare_reports_bad_allowed_file_before_repo_check(tmp_path):
    packet = _packet_dict(allowed_files=["src/a.py."])
    with pytest.raises(RunnerError) as exc:
        prepare(
            packet,
            repo_root=tmp_path / "not-a-repo",
            worktree_root=tmp_path / "wt",
        )
    assert "allowed file" in str(exc.value)
    assert not (tmp_path / "wt").exists()


def test_control_valid_paths_and_checks_are_preserved():
    packet = _validate(
        allowed_files=[
            "src/atomzero/claims.py",
            "tests/test_claims.py",
            "docs/notes file.md",
            "new dir/new file.txt",
        ],
        checks=["pytest:tests/test_claims.py", "manual:review"],
    )
    assert packet["allowed_files"] == [
        "src/atomzero/claims.py",
        "tests/test_claims.py",
        "docs/notes file.md",
        "new dir/new file.txt",
    ]
    assert packet["checks"] == [
        "pytest:tests/test_claims.py", "manual:review"]


def test_control_existing_unsafe_paths_still_rejected():
    for bad in ("", "..", "/abs.py", "C:/x.py", "../x.py",
                "~/x.py", "src/../escape.py", "//server/share/x.py",
                r"\\server\share\x.py"):
        with pytest.raises(RunnerError):
            _validate(allowed_files=[bad])
    for check in ("pytest:C:/temp/x.py", "pytest:/tmp/x.py"):
        with pytest.raises(RunnerError):
            _validate(checks=[check])


def test_control_empty_blank_and_tilde_allowed_files_rejected():
    for bad in ("", "   ", "~/escape.py"):
        with pytest.raises(RunnerError):
            _validate(allowed_files=[bad])


def test_control_unknown_check_kind_and_empty_target_rejected():
    for check in ("shell:echo nope", "manual:", "pytest:"):
        with pytest.raises(RunnerError):
            _validate(checks=[check])


def test_control_packet_human_gate_fields_are_required():
    for overrides in (
        {"requires_human": False},
        {"auto_start": True},
        {"handoff": "local"},
        {"allowed_files": []},
        {"checks": []},
    ):
        with pytest.raises(RunnerError):
            _validate(**overrides)


def test_control_packet_returns_original_mapping():
    packet = _packet_dict()
    assert _packet(packet) is packet
