"""Hidden audit61 tests 1/4: briefing._tag_audit_event_line non-list task_ids.

Target: atomzero/briefing.py::_tag_audit_event_line(). The helper builds the
IDs suffix with `", ".join(f"#{value}" for value in event.get("task_ids", []))`
without checking the value type: a persisted/hand-built audit event whose
`task_ids` is an int, bool, None or float raises TypeError ('not iterable'),
and a dict/string silently iterates keys/characters into bogus `#...` ids.
Non-list/tuple task_ids must be ignored (no IDs suffix), while list/tuple ids
and the rest of the rendered line stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from atomzero.briefing import _tag_audit_event_line


def _event(action="delete_tag", **extra):
    event = {
        "ts": "2026-01-02T03:04", "action": action, "tag": "focus",
    }
    event.update(extra)
    return event


# ---------------------------------------------------------------- defects

def test_defect_int_task_ids_ignored_in_delete_line():
    line = _tag_audit_event_line(_event(task_ids=5, updated=2, open=1, done=1))
    assert "delete tag 'focus'" in line
    assert "2 task(s) (1 open, 1 done)" in line
    assert "[" not in line


def test_defect_none_task_ids_ignored_in_delete_line():
    line = _tag_audit_event_line(_event(task_ids=None, updated=1))
    assert "delete tag 'focus'" in line
    assert "[" not in line


def test_defect_bool_task_ids_ignored_in_delete_line():
    line = _tag_audit_event_line(_event(task_ids=True, updated=1))
    assert "delete tag 'focus'" in line
    assert "[" not in line


def test_defect_dict_task_ids_does_not_render_keys():
    line = _tag_audit_event_line(_event(task_ids={"a": 1, "b": 2}))
    assert "#a" not in line
    assert "#b" not in line
    assert "[" not in line


def test_defect_string_task_ids_does_not_render_characters():
    line = _tag_audit_event_line(_event(task_ids="12"))
    assert "#1" not in line
    assert "#2" not in line
    assert "[" not in line


def test_defect_float_task_ids_ignored_in_undo_line():
    line = _tag_audit_event_line(_event(action="undo_tag_delete",
                                        task_ids=3.5, restored=1))
    assert "undo delete tag 'focus'" in line
    assert "restored 1 task(s)" in line
    assert "[" not in line


def test_defect_int_task_ids_ignored_in_undo_line():
    line = _tag_audit_event_line(_event(action="undo_tag_delete",
                                        task_ids=7, restored=2))
    assert "undo delete tag 'focus'" in line
    assert "[" not in line


# ---------------------------------------------------------------- controls

def test_control_list_task_ids_render_unchanged():
    line = _tag_audit_event_line(_event(task_ids=[1, 2], updated=2,
                                        open=1, done=1))
    assert line == (
        "2026-01-02T03:04 | delete tag 'focus' | "
        "2 task(s) (1 open, 1 done) [#1, #2]"
    )


def test_control_tuple_task_ids_render_unchanged():
    line = _tag_audit_event_line(_event(task_ids=(4, 9), updated=1))
    assert line.endswith("[#4, #9]")


def test_control_empty_or_missing_task_ids_unchanged():
    for event in (_event(task_ids=[]), _event()):
        line = _tag_audit_event_line(event)
        assert "delete tag 'focus'" in line
        assert "[" not in line


def test_control_undo_extra_fields_unchanged():
    line = _tag_audit_event_line(_event(
        action="undo_tag_delete", task_ids=[3], restored=1,
        already=2, skipped=4))
    assert line == (
        "2026-01-02T03:04 | undo delete tag 'focus' | "
        "restored 1 task(s) [#3] | 2 already had it | 4 skipped"
    )


def test_control_string_ids_in_list_render_unchanged():
    line = _tag_audit_event_line(_event(task_ids=["a", "b"], updated=1))
    assert line.endswith("[#a, #b]")
