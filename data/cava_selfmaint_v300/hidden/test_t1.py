"""Hidden tests for agent_bridge unsafe Windows path segments.

Defect: _repository_relative rejects exact ".", "..", "~", drive/UNC/absolute
paths, but accepts a colon inside a relative component (NTFS alternate data
stream syntax such as "a.py:stream" or "a.py::$DATA") and components with
trailing dots/spaces (Windows path aliases such as ".. " or "a.py.").
"""
from __future__ import annotations

import pytest

from atomzero.agent_bridge import build_task_packet


ACTION = {
    "action_id": "imp-01-test",
    "kind": "test",
    "title": "Test action",
    "detail": "Apply an allowed change.",
    "acceptance": "run the gate",
    "requires_human": True,
}


def _packet(allowed_files, checks=("manual:review",)):
    return build_task_packet(
        ACTION, allowed_files=list(allowed_files), checks=list(checks))


@pytest.mark.parametrize("bad", [
    "src/atomzero/claims.py:stream",
    "a.txt::$DATA",
    "src/a.py:Zone.Identifier",
])
def test_allowed_file_rejects_colon_ads_path(bad):
    with pytest.raises(ValueError):
        _packet([bad])


@pytest.mark.parametrize("check", [
    "pytest:tests/test_claims.py:stream",
    "aisc:docs/aisc/spec.toml::$DATA",
])
def test_check_target_rejects_colon_ads_path(check):
    with pytest.raises(ValueError):
        _packet(["a.py"], checks=[check])


@pytest.mark.parametrize("bad", [
    ".. /escape.py",
    "src/.. /escape.py",
    "src/foo /a.py",
    "src/a.py.",
    "src/.. /nested/a.py",
])
def test_paths_with_trailing_dot_or_space_segments_rejected(bad):
    with pytest.raises(ValueError):
        _packet([bad])


def test_control_valid_paths_and_checks_unchanged():
    packet = _packet(
        ["src/atomzero/claims.py", "tests/test_claims.py",
         "docs/notes file.md"],
        checks=["pytest:tests/test_claims.py", "manual:review"])
    assert packet["allowed_files"] == [
        "src/atomzero/claims.py", "tests/test_claims.py",
        "docs/notes file.md"]
    assert packet["checks"] == [
        "pytest:tests/test_claims.py", "manual:review"]
    assert packet["requires_human"] is True
    assert packet["auto_start"] is False


def test_control_existing_unsafe_paths_still_rejected():
    for bad in ("", ".", "..", "/abs.py", "C:/x.py", "../x.py", "~/x.py",
                "src//x.py"):
        with pytest.raises(ValueError):
            _packet([bad])


def test_control_windows_drive_and_unc_paths_still_rejected():
    for bad in ("C:/x.py", "//server/share/x.py", "\\\\server\\share\\x.py"):
        with pytest.raises(ValueError):
            _packet([bad])
