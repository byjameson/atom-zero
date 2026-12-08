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
