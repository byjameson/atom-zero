"""Hidden audit70 tests: CavaAgent.memory_answer non-string text.

Target: atomzero/cava_agent.py::CavaAgent.memory_answer(). The guard
_looks_like_memory_query(text) coerces via str(text or ""), so non-string
inputs that look query-like pass, then pattern.search(text) raises TypeError
on the original object instead of returning None for a non-text query.
Non-string input must return None; string queries and imperative turns stay
unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import pytest

from atomzero.cava_agent import CavaAgent


@pytest.fixture
def agent():
    instance = CavaAgent()
    try:
        yield instance
    finally:
        instance.close()


# ---------------------------------------------------------------- defects

def test_defect_int_text_returns_none(agent):
    assert agent.memory_answer(123) is None


def test_defect_float_text_returns_none(agent):
    assert agent.memory_answer(3.14) is None


def test_defect_list_text_returns_none(agent):
    assert agent.memory_answer(["open tasks?"]) is None


def test_defect_dict_text_returns_none(agent):
    assert agent.memory_answer({"text": "open tasks?"}) is None


def test_defect_bytes_text_returns_none(agent):
    assert agent.memory_answer(b"open tasks?") is None


def test_defect_bool_text_returns_none(agent):
    assert agent.memory_answer(True) is None


# ---------------------------------------------------------------- controls

def test_control_none_and_empty_string_return_none(agent):
    assert agent.memory_answer(None) is None
    assert agent.memory_answer("") is None
    assert agent.memory_answer("   ") is None


def test_control_open_tasks_query_after_observe(agent):
    agent.observe("user", "add task buy milk")
    result = agent.memory_answer("what are my open tasks?")
    assert isinstance(result, dict)
    assert "Open tasks:" in result["reply"]
    assert "add task buy milk" in result["reply"]


def test_control_status_query_returns_summary(agent):
    agent.observe("user", "add task buy milk")
    result = agent.memory_answer("what is the status?")
    assert isinstance(result, dict)
    assert "Open tasks: 1;" in result["reply"]
    assert "constraints: 0; decisions: 0" in result["reply"]


def test_control_decisions_query_returns_none_placeholder(agent):
    result = agent.memory_answer("which decisions?")
    assert isinstance(result, dict)
    assert result["reply"] == "Active decisions: none."


def test_control_imperative_turn_is_not_memory_answer(agent):
    assert agent.memory_answer("add task buy milk") is None


def test_control_str_subclass_follows_query_path(agent):
    class Text(str):
        pass

    result = agent.memory_answer(Text("what is the status?"))
    assert isinstance(result, dict)
    assert "Open tasks:" in result["reply"]


def test_control_non_matching_question_returns_none(agent):
    assert agent.memory_answer("hello?") is None
