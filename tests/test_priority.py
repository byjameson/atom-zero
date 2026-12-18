"""Deterministic, explainable task importance."""
from __future__ import annotations

from datetime import datetime, timezone

from atomzero.cava_agent import CavaAgent
from atomzero.priority import priority_tag, rank_tasks, score_task


def record(value: str, *, state: str = "open", tags=None,
           valid_from: str = "2026-12-01T00:00:00", record_id: str = "m_1"):
    return {"id": record_id, "type": "task", "value": value, "state": state,
            "tags": tags or [], "valid_from": valid_from}


NOW = datetime(2026, 12, 9, tzinfo=timezone.utc)


def test_priority_tag_is_closed() -> None:
    assert priority_tag("Kritik: release gate") == "priority:critical"
    assert priority_tag("acil upload") == "priority:high"
    assert priority_tag("high priority fix") == "priority:high"
    assert priority_tag("low priority cleanup") == "priority:low"
    assert priority_tag("upload the dataset") is None


def test_priority_tag_scores_higher() -> None:
    critical = score_task(
        record("ship", tags=["priority:critical"]), now=NOW)
    normal = score_task(record("ship"), now=NOW)
    assert critical["score"] > normal["score"]
    assert "priority:critical" in critical["reasons"]


def test_state_and_due_change_score() -> None:
    blocked = score_task(record("fix", state="blocked"), now=NOW)
    open_task = score_task(record("fix"), now=NOW)
    assert blocked["score"] > open_task["score"]
    due = score_task(
        record("fix", tags=["due:2026-12-10"]), now=NOW)
    overdue = score_task(
        record("fix", tags=["due:2026-12-01"]), now=NOW)
    assert due["score"] > open_task["score"]
    assert overdue["score"] > due["score"]


def test_multiple_due_tags_are_deterministic() -> None:
    tags = [
        "due:2026-12-20", "due:2026-12-05", "due:2026-12-02",
        "due:2026-12-01", "due:not-a-date",
    ]
    first = score_task(record("fix", tags=tags), now=NOW)
    assert "overdue:2026-12-01" in first["reasons"]
    # The same record as one due tag must score identically: the earliest
    # tag wins regardless of set iteration order.
    assert first == score_task(
        record("fix", tags=["due:2026-12-01"]), now=NOW)
    for attempt in range(6):
        reordered = list(reversed(tags)) if attempt % 2 else list(tags)
        assert score_task(
            record("fix", tags=reordered), now=NOW) == first
    upcoming = score_task(
        record("fix", tags=["due:2026-12-20", "due:2026-12-10"]), now=NOW)
    assert upcoming["reasons"][-1] == "due:2026-12-10"


def test_age_is_capped() -> None:
    old = score_task(
        record("old", valid_from="2026-01-01T00:00:00"), now=NOW)
    new = score_task(
        record("new", valid_from="2026-12-08T00:00:00"), now=NOW)
    assert old["score"] > new["score"]
    assert old["score"] <= 3.0


def test_rank_tasks_is_stable_and_non_mutating() -> None:
    rows = [
        record("normal", valid_from="2026-12-02T00:00:00", record_id="m_2"),
        record("critical", tags=["priority:critical"],
               valid_from="2026-12-03T00:00:00", record_id="m_1"),
        record("normal-b", valid_from="2026-12-02T00:00:00", record_id="m_3"),
    ]
    ranked = rank_tasks(rows, now=NOW)
    assert [row["value"] for row in ranked][0] == "critical"
    assert "score" not in rows[0]
    assert [row["value"] for row in rank_tasks(rows, now=NOW)] == [
        row["value"] for row in ranked]


def test_add_turn_tags_priority() -> None:
    from atomzero.conversation_memory import ConversationMemory

    memory = ConversationMemory(":memory:")
    memory.add_turn("s", "user", "Acil: upload the dataset")
    memory.add_turn("s", "user", "Kritik: upload the release gate")
    tasks = memory.records("s", "task")
    tags = {task["value"]: task["tags"] for task in tasks}
    assert "priority:high" in tags["Acil: upload the dataset"]
    assert "priority:critical" in tags["Kritik: upload the release gate"]
    ranked = rank_tasks(tasks, now=NOW)
    assert ranked[0]["value"] == "Kritik: upload the release gate"
    assert "priority:critical" in ranked[0]["reasons"]
    memory.close()


def test_agent_ranks_and_answers_priority_query() -> None:
    agent = CavaAgent()
    agent.observe("user", "Acil: upload the dataset")
    agent.observe("user", "Check the logs")
    ranked = agent.ranked_tasks()
    assert ranked[0]["value"] == "Acil: upload the dataset"
    answer = agent.memory_answer("öncelik sırası nedir?")
    assert answer is not None
    assert "Tasks by priority" in answer["reply"]
    assert answer["tool_calls"][0]["view"] == "priority"
    agent.close()


def test_agent_priority_answer_excludes_done_tasks() -> None:
    agent = CavaAgent()
    result = agent.observe("user", "Kritik: upload the release gate")
    agent.memory.transition(result["records"][0], "done")

    assert agent.ranked_tasks() == []
    answer = agent.memory_answer("öncelik sırası nedir?")
    assert answer is not None
    assert answer["reply"] == "Tasks by priority: none."
    assert [row["value"] for row in agent.views()["done"]] == [
        "Kritik: upload the release gate"]
    agent.close()


def test_a_task_due_today_is_not_overdue():
    from datetime import datetime, timezone

    from atomzero.priority import score_task

    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    today = score_task({"id": "t", "tags": ["due:2026-12-09"],
                        "valid_from": ""}, now=now)
    yesterday = score_task({"id": "t", "tags": ["due:2026-12-08"],
                            "valid_from": ""}, now=now)
    assert today["score"] == 3.5
    assert today["reasons"] == ["due:2026-12-09"]
    assert yesterday["score"] == 4.0


def test_uppercase_turkish_priority_words_are_recognized():
    from atomzero.priority import priority_tag

    assert priority_tag("AC\u0130L: upload the dataset") == "priority:high"
    assert priority_tag(
        "KR\u0130T\u0130K: release gate") == "priority:critical"


def test_an_unknown_valid_from_sorts_last():
    from datetime import datetime, timezone

    from atomzero.priority import rank_tasks

    now = datetime(2026, 12, 9, tzinfo=timezone.utc)
    rows = rank_tasks([
        {"id": "dated", "tags": [], "valid_from": "2026-12-09T00:00:00"},
        {"id": "bad", "tags": [], "valid_from": "not-a-date"},
    ], now=now)
    assert [row["id"] for row in rows] == ["dated", "bad"]
