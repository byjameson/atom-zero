"""Hidden tests for chat_human._parse_due huge day offsets.

Defect: chat_human._parse_due computes date.today() + timedelta(days=int(...))
without catching OverflowError/ValueError, so a malformed huge 'in N days'
value leaks OverflowError through reschedule_task and chat respond instead of
returning '' (invalid due date) as the parser contract requires.
"""
from __future__ import annotations

from datetime import date, timedelta

import pytest

from atomzero.chat_human import ChatHuman, _parse_due


def test_parse_due_rejects_ten_digit_day_count():
    assert _parse_due("in 9999999999 days") == ""
    assert _parse_due("9999999999 days") == ""


def test_parse_due_rejects_c_int_overflow_day_count():
    assert _parse_due("in 99999999999999999999 days") == ""


def test_parse_due_rejects_extremely_long_digit_count():
    assert _parse_due("in " + "9" * 5000 + " days") == ""


def test_reschedule_task_raises_value_error_not_overflow(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    tid = human.add_task("demo")
    with pytest.raises(ValueError, match="due date must be"):
        human.reschedule_task(tid, "in 9999999999 days")
    assert human.data["tasks"][0]["due"] == ""
    assert human.data["tasks"][0]["id"] == tid


def test_chat_add_task_with_huge_due_reports_parse_error(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    reply = human.respond("add task buy milk due in 9999999999 days")
    assert "could not read the due date" in reply
    assert human.data["tasks"] == []


def test_chat_reschedule_with_huge_due_reports_error(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    tid = human.add_task("demo")
    reply = human.respond("reschedule task 1 due in 9999999999 days")
    assert "due date must be" in reply
    assert human.data["tasks"][0]["id"] == tid
    assert human.data["tasks"][0]["due"] == ""


def test_control_parse_due_normal_values():
    assert _parse_due("in 3 days") == (
        date.today() + timedelta(days=3)).isoformat()
    assert _parse_due("3 days") == (
        date.today() + timedelta(days=3)).isoformat()
    assert _parse_due("tomorrow") == (
        date.today() + timedelta(days=1)).isoformat()
    assert _parse_due("today") == date.today().isoformat()
    assert _parse_due("next week") == ""


def test_control_reschedule_and_add_task_normal(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    tid = human.add_task("demo")
    task = human.reschedule_task(tid, "in 2 days")
    assert task["due"] == (date.today() + timedelta(days=2)).isoformat()
    reply = human.respond("add task normal due tomorrow")
    assert "Added task" in reply
    assert len(human.data["tasks"]) == 2
    assert human.data["tasks"][1]["due"] == (
        date.today() + timedelta(days=1)).isoformat()
