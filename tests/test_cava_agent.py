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
