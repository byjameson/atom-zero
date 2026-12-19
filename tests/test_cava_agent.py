"""Cava Agent tests: naming + memory-backed context."""
from __future__ import annotations

from atomzero.cava_agent import AGENT_NAME, CavaAgent


def test_agent_name() -> None:
    assert AGENT_NAME == "Cava Agent"
    assert CavaAgent.name == "Cava Agent"


def test_observe_and_compile_context() -> None:
    agent = CavaAgent()
    agent.observe("user", "3. seed bitmeden yayınlama")
    agent.observe("user", "artık yayınlayabilirsin")
    context = agent.context("yayın")
    assert "ACTIVE CONSTRAINTS" not in context
    assert "DECISIONS" in context
    agent.close()


class FakeSession:
    def __init__(self) -> None:
        self.seen: list[str] = []

    def chat(self, text: str) -> dict:
        self.seen.append(text)
        return {"reply": "ok", "tool_calls": [], "sources": []}


def test_respond_delegates_normal_turn() -> None:
    fake = FakeSession()
    agent = CavaAgent(session=fake)
    result = agent.respond("merhaba")
    assert result["reply"] == "ok"
    assert fake.seen == ["merhaba"]
    assert len(agent.memory.export("default")["events"]) == 2
    agent.close()


def test_respond_short_circuits_state_change() -> None:
    fake = FakeSession()
    agent = CavaAgent(session=fake)
    agent.observe("user", "seed 23'ü çalıştır")
    result = agent.respond("seed 23'ü iptal et")
    assert "state transition" in result["reply"]
    assert fake.seen == []
    agent.close()


def test_memory_constraint_query_without_model() -> None:
    fake = FakeSession()
    agent = CavaAgent(session=fake)
    agent.observe("user", "Asla ücretli GPU açma")
    result = agent.respond("kısıtlar neler?")
    assert "Active constraints" in result["reply"]
    assert "ücretli GPU" in result["reply"]
    assert fake.seen == []
    agent.close()


def test_memory_summary_query() -> None:
    fake = FakeSession()
    agent = CavaAgent(session=fake)
    agent.observe("user", "seed 23'ü çalıştır")
    result = agent.respond("durum")
    assert "Open tasks: 1" in result["reply"]
    assert fake.seen == []
    agent.close()


def test_wire_session_context_is_opt_in() -> None:
    fake = FakeSession()
    agent = CavaAgent(session=fake)
    agent.observe("user", "Asla ücretli GPU açma")
    assert not hasattr(fake, "context_provider")
    agent.wire_session_context()
    context = fake.context_provider("GPU")
    assert "CONSTRAINTS" in context
    assert "ücretli GPU" in context
    agent.close()


def test_wire_session_context_can_use_hybrid_search() -> None:
    fake = FakeSession()
    agent = CavaAgent(session=fake)
    agent.observe("assistant", "the deployment check is running")
    for index in range(10):
        agent.observe("assistant", f"the report {index} is done")
    agent.memory.db.execute(
        "UPDATE records SET valid_from=? WHERE value LIKE ?",
        ("2020-01-01T00:00:00", "the deployment%"))
    agent.memory.db.commit()
    agent.wire_session_context(search_mode="hybrid")
    context = fake.context_provider("deploymnt")
    assert "deployment" in context
    agent.close()


def test_wire_session_context_requires_session() -> None:
    agent = CavaAgent()
    try:
        agent.wire_session_context()
    except ValueError as exc:
        assert "no agent session" in str(exc)
    else:
        raise AssertionError("expected ValueError")
    agent.close()


def _observe_task(agent: CavaAgent, text: str) -> str:
    result = agent.observe("user", text)
    assert len(result["records"]) == 1
    return result["records"][0]


def test_ranked_tasks_skips_terminal_but_views_keep_them() -> None:
    agent = CavaAgent()
    done_id = _observe_task(agent, "Kritik: upload the release gate")
    cancelled_id = _observe_task(agent, "Acil: upload the dataset")
    blocked_id = _observe_task(agent, "Check the logs")
    open_id = _observe_task(agent, "next report")
    agent.memory.transition(done_id, "done")
    agent.memory.transition(cancelled_id, "cancelled")
    agent.memory.transition(blocked_id, "blocked")
    agent.memory.transition(open_id, "in_progress")

    ranked_ids = {row["id"] for row in agent.ranked_tasks()}
    assert ranked_ids == {blocked_id, open_id}

    views = agent.views()
    assert [row["id"] for row in views["done"]] == [done_id]
    assert [row["id"] for row in views["cancelled"]] == [cancelled_id]
    assert {row["id"] for row in views["todo"]} == {blocked_id, open_id}

    answer = agent.memory_answer("öncelik sırası nedir?")
    assert answer is not None
    assert "upload the release gate" not in answer["reply"]
    assert "upload the dataset" not in answer["reply"]
    assert "Check the logs" in answer["reply"]
    assert "next report" in answer["reply"]
    agent.close()


def test_priority_answer_none_when_only_terminal_tasks() -> None:
    agent = CavaAgent()
    done_id = _observe_task(agent, "Kritik: upload the release gate")
    cancelled_id = _observe_task(agent, "Acil: upload the dataset")
    agent.memory.transition(done_id, "done")
    agent.memory.transition(cancelled_id, "cancelled")

    assert agent.ranked_tasks() == []
    answer = agent.memory_answer("öncelik sırası nedir?")
    assert answer is not None
    assert answer["reply"] == "Tasks by priority: none."

    views = agent.views()
    assert [row["id"] for row in views["done"]] == [done_id]
    assert [row["id"] for row in views["cancelled"]] == [cancelled_id]
    agent.close()


def test_a_memory_question_does_not_answer_itself():
    from atomzero.cava_agent import CavaAgent

    agent = CavaAgent()
    agent.observe("user", "send the lunch report")
    reply = agent.respond("next")["reply"]
    assert "next" not in reply
    assert "send the lunch report" in reply


def test_a_tool_turn_is_recorded_as_a_tool_source():
    from atomzero.cava_agent import CavaAgent

    agent = CavaAgent()
    agent.observe("tool", "upload finished")
    assert agent.memory.export("default")["events"][-1]["source"] == "tool"


def test_a_missing_reply_is_not_recorded_as_none():
    from atomzero.cava_agent import CavaAgent

    class S:
        def chat(self, text):
            return {"reply": None, "tool_calls": [], "sources": []}

    agent = CavaAgent(session=S())
    result = agent.respond("hello")
    assert result["reply"] == ""
    events = agent.memory.export("default")["events"]
    assert [e["role"] for e in events] == ["user"]


def test_close_leaves_an_injected_memory_open():
    from atomzero.cava_agent import CavaAgent
    from atomzero.conversation_memory import ConversationMemory

    memory = ConversationMemory(":memory:")
    first, second = CavaAgent(memory=memory), CavaAgent(memory=memory)
    first.close()
    try:
        assert second.records() == []
    finally:
        memory.close()


def test_the_returned_memory_includes_the_assistant_records():
    from atomzero.cava_agent import CavaAgent

    class S:
        def chat(self, text):
            return {"reply": "upload finished", "tool_calls": [],
                    "sources": []}

    agent = CavaAgent(session=S())
    result = agent.respond("hello")
    ids = [record["id"] for record in agent.records()]
    assert result["memory"]["records"] == ids


def test_a_memory_query_does_not_create_records():
    from atomzero.cava_agent import CavaAgent

    agent = CavaAgent()
    agent.observe("user", "send the lunch report")
    agent.respond("next")
    assert [record["value"] for record in agent.views()["todo"]] == [
        "send the lunch report"]


def test_respond_applies_a_cancel_rule_transition():
    from atomzero.cava_agent import CavaAgent

    agent = CavaAgent()
    agent.observe("user", "Always run the tests before publishing.")
    result = agent.respond("Cancel that rule.")
    assert "state transition" in result["reply"]
    assert agent.records(type="constraint", state="active") == []
    revoked = agent.records(type="constraint", state="revoked")
    assert len(revoked) == 1


def test_an_imperative_with_a_query_word_is_still_recorded():
    from atomzero.cava_agent import CavaAgent

    agent = CavaAgent()
    agent.respond("send the next report")
    assert [row["value"] for row in agent.records()] == ["send the next report"]
    agent2 = CavaAgent()
    agent2.respond("check the status endpoint")
    assert [row["value"] for row in agent2.records()] == [
        "check the status endpoint"]

