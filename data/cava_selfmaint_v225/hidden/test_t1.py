"""Hidden tests for agent_bridge.build_task_packet action field types."""
from __future__ import annotations

import pytest

from atomzero.agent_bridge import build_task_packet


def _v223_action():
    return {
        "action_id": "imp-01",
        "kind": "conflicts",
        "title": "T",
        "detail": "D",
        "acceptance": "done",
        "requires_human": True,
    }


@pytest.mark.parametrize(("field", "bad"), [
    ("action_id", 123),
    ("action_id", True),
    ("kind", 123),
    ("kind", ["x"]),
    ("title", 123),
    ("title", False),
    ("detail", ["d"]),
    ("acceptance", 123),
    ("acceptance", True),
])
def test_build_task_packet_rejects_non_string_action_fields(field, bad):
    action = _v223_action()
    action[field] = bad
    with pytest.raises(ValueError):
        build_task_packet(
            action, allowed_files=["a.py"], checks=["pytest:a.py"])


def test_control_valid_action_is_built_unchanged():
    packet = build_task_packet(
        _v223_action(), allowed_files=["a.py"],
        checks=["pytest:a.py"], repository="C:/work/atom-zero")
    assert packet["action_id"] == "imp-01"
    assert packet["kind"] == "conflicts"
    assert packet["title"] == "T"
    assert packet["goal"] == "D"
    assert packet["acceptance"] == "done"
    assert packet["requires_human"] is True
    assert packet["auto_start"] is False


def test_control_optional_title_and_detail_defaults_unchanged():
    action = _v223_action()
    action.pop("title")
    action.pop("detail")
    packet = build_task_packet(
        action, allowed_files=["a.py"], checks=["manual:review"])
    assert packet["title"] == "Conflicts"
    assert packet["goal"] == "Conflicts"
    assert packet["acceptance"] == "done"

    explicit_none = _v223_action()
    explicit_none["title"] = None
    explicit_none["detail"] = None
    packet = build_task_packet(
        explicit_none, allowed_files=["a.py"], checks=["manual:review"])
    assert packet["title"] == "Conflicts"
    assert packet["goal"] == "Conflicts"


def test_control_missing_or_empty_required_fields_still_rejected():
    for field in ("action_id", "kind", "acceptance"):
        action = _v223_action()
        action.pop(field)
        with pytest.raises(ValueError):
            build_task_packet(
                action, allowed_files=["a.py"], checks=["manual:review"])
    action = _v223_action()
    action["acceptance"] = "   "
    with pytest.raises(ValueError):
        build_task_packet(
            action, allowed_files=["a.py"], checks=["manual:review"])
    action = _v223_action()
    action["requires_human"] = False
    with pytest.raises(ValueError):
        build_task_packet(
            action, allowed_files=["a.py"], checks=["manual:review"])


def test_control_file_and_check_validation_unchanged():
    with pytest.raises(ValueError):
        build_task_packet(
            _v223_action(), allowed_files=["../x.py"], checks=["pytest:a.py"])
    with pytest.raises(ValueError):
        build_task_packet(
            _v223_action(), allowed_files=["a.py"], checks=["shell:dir"])
    packet = build_task_packet(
        _v223_action(), allowed_files=["a.py"], checks=["manual:review"],
        constraints=["do not touch data"])
    assert packet["constraints"] == ["do not touch data"]
