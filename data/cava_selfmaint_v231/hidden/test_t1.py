"""Hidden tests for AgentSession.plan_runs non-positive limit handling."""
from __future__ import annotations

import pytest

from atomzero.agent_runtime import AgentSession


def _v229_session(tmp_path):
    return AgentSession("v229", tmp_path / "memory.json")


def _v229_runs(count=2):
    return [
        {"at": f"2026-12-09T00:{index:02d}:00", "status": "ok",
         "tools": ["time"], "side_effects": [], "confirm": False,
         "error": ""}
        for index in range(count)
    ]


@pytest.mark.parametrize("limit", [0, -1, -5, -25])
def test_plan_runs_nonpositive_limit_returns_empty(tmp_path, limit):
    session = _v229_session(tmp_path)
    session.human.data["plan_runs"] = _v229_runs(3)
    assert session.plan_runs(limit) == []


def test_control_positive_limits_and_newest_first_unchanged(tmp_path):
    session = _v229_session(tmp_path)
    session.human.data["plan_runs"] = _v229_runs(5)
    assert [run["at"] for run in session.plan_runs(1)] == ["2026-12-09T00:04:00"]
    assert [run["at"] for run in session.plan_runs(3)] == [
        "2026-12-09T00:02:00", "2026-12-09T00:03:00", "2026-12-09T00:04:00"]
    assert len(session.plan_runs()) == 5


def test_control_limit_capped_at_twenty(tmp_path):
    session = _v229_session(tmp_path)
    session.human.data["plan_runs"] = _v229_runs(25)
    rows = session.plan_runs(99)
    assert len(rows) == 20
    assert rows[0]["at"] == "2026-12-09T00:05:00"
    assert rows[-1]["at"] == "2026-12-09T00:24:00"


def test_control_non_list_store_and_non_dict_entries_unchanged(tmp_path):
    session = _v229_session(tmp_path)
    session.human.data["plan_runs"] = "not-a-list"
    assert session.plan_runs(5) == []
    session.human.data["plan_runs"] = [
        {"at": "ok", "status": "ok"}, "corrupt", {"at": "ok2"}]
    assert session.plan_runs(5) == [
        {"at": "ok", "status": "ok"}, {"at": "ok2"}]


def test_control_returned_rows_are_deep_copies(tmp_path):
    session = _v229_session(tmp_path)
    stored = {"at": "ok", "status": "ok", "tools": ["time"],
              "meta": {"n": 1}}
    session.human.data["plan_runs"] = [stored]
    rows = session.plan_runs(1)
    rows[0]["tools"].append("mutated")
    rows[0]["meta"]["n"] = 99
    assert session.human.data["plan_runs"][0]["tools"] == ["time"]
    assert session.human.data["plan_runs"][0]["meta"]["n"] == 1
