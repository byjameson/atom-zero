"""Hidden audit71 tests: briefing.due_soon_tasks non-finite days overflow.

Target: atomzero/briefing.py::due_soon_tasks(). It converts days with
int(days) inside except (TypeError, ValueError); non-finite floats (+/-inf,
JSON 1e400) raise OverflowError and crash instead of falling back to 7 like
nan/malformed strings. Non-finite days must fall back to 7; valid/clamped
days, open-task filtering, today handling and empty sessions stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import copy

from atomzero.briefing import due_soon_tasks

TODAY = "2026-01-01"


def _session():
    return {"tasks": [
        {"id": 1, "text": "today+2", "status": "open",
         "due": "2026-01-03"},
        {"id": 2, "text": "today+20", "status": "open",
         "due": "2026-01-21"},
        {"id": 3, "text": "done soon", "status": "done",
         "due": "2026-01-03"},
        {"id": 4, "text": "no due", "status": "open"},
    ]}


def _ids(result):
    return [task["id"] for task in result]


# ---------------------------------------------------------------- defects

def test_defect_positive_inf_equals_seven_days():
    session = _session()
    assert due_soon_tasks(session, days=float("inf"), today=TODAY) == \
        due_soon_tasks(session, days=7, today=TODAY)


def test_defect_negative_inf_equals_seven_days():
    session = _session()
    assert due_soon_tasks(session, days=float("-inf"), today=TODAY) == \
        due_soon_tasks(session, days=7, today=TODAY)


def test_defect_large_json_float_inf_equals_seven_days():
    session = _session()
    assert due_soon_tasks(session, days=1e400, today=TODAY) == \
        due_soon_tasks(session, days=7, today=TODAY)


def test_defect_inf_returns_inside_window_only():
    result = due_soon_tasks(_session(), days=float("inf"), today=TODAY)
    assert _ids(result) == [1]
    assert result[0]["text"] == "today+2"


def test_defect_inf_does_not_mutate_session():
    session = _session()
    before = copy.deepcopy(session)
    due_soon_tasks(session, days=float("inf"), today=TODAY)
    assert session == before


# ---------------------------------------------------------------- controls

def test_control_nan_still_falls_back_to_seven():
    session = _session()
    assert due_soon_tasks(session, days=float("nan"), today=TODAY) == \
        due_soon_tasks(session, days=7, today=TODAY)


def test_control_bad_and_none_days_fall_back_to_seven():
    session = _session()
    expected = due_soon_tasks(session, days=7, today=TODAY)
    assert due_soon_tasks(session, days="bad", today=TODAY) == expected
    assert due_soon_tasks(session, days=None, today=TODAY) == expected


def test_control_valid_and_huge_positive_days_clamped():
    assert due_soon_tasks(_session(), days=1, today=TODAY) == []
    assert _ids(due_soon_tasks(
        _session(), days=10**9, today=TODAY)) == [1, 2]


def test_control_open_status_filtering_and_fields_unchanged():
    result = due_soon_tasks(_session(), days=7, today=TODAY)
    assert _ids(result) == [1]
    assert result[0]["status"] == "open"
    assert result[0]["due"] == "2026-01-03"


def test_control_empty_and_none_session_return_empty():
    assert due_soon_tasks({"tasks": []}, days=7, today=TODAY) == []
    assert due_soon_tasks(None, days=7, today=TODAY) == []
    assert due_soon_tasks({"tasks": "bad"}, days=7, today=TODAY) == []
