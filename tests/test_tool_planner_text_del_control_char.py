"""Hidden audit63 tests: tool_planner._text DEL control character.

Target: atomzero/tool_planner.py::_text(). It rejects ord(ch) < 32 except
tab/newline, but accepts DEL (0x7f) although the validation contract rejects
control characters. DEL in plan text args and planner_prompt requests must
raise ToolPlanError; existing NUL rejection, allowed tab/newline, ordinary
Unicode and valid plans stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import pytest

from atomzero.tool_planner import (
    ToolPlanError,
    planner_prompt,
    validate_plan,
)


def _step(tool, args):
    return validate_plan([{"tool": tool, "args": args}])


# ---------------------------------------------------------------- defects

def test_defect_calculator_expression_del_rejected():
    with pytest.raises(ToolPlanError, match="control characters"):
        _step("calculator", {"expression": "1+1\x7f"})


def test_defect_search_docs_query_del_rejected():
    with pytest.raises(ToolPlanError, match="control characters"):
        _step("search_docs", {"query": "docs\x7fquery"})


def test_defect_evidence_source_and_section_del_rejected():
    with pytest.raises(ToolPlanError, match="control characters"):
        _step("evidence", {"source": "a\x7f.txt"})
    with pytest.raises(ToolPlanError, match="control characters"):
        _step("evidence", {"source": "a.txt", "section": "sec\x7f1"})


def test_defect_task_add_del_rejected():
    with pytest.raises(ToolPlanError, match="control characters"):
        _step("task_add", {"text": "buy\x7fmilk"})


def test_defect_research_query_del_rejected():
    with pytest.raises(ToolPlanError, match="control characters"):
        _step("research", {"query": "topic\x7f"})


def test_defect_planner_prompt_del_rejected():
    with pytest.raises(ToolPlanError, match="control characters"):
        planner_prompt("plan\x7fsomething")


# ---------------------------------------------------------------- controls

def test_control_c0_control_characters_still_rejected():
    with pytest.raises(ToolPlanError, match="control characters"):
        _step("calculator", {"expression": "1+1\x00"})
    with pytest.raises(ToolPlanError, match="control characters"):
        _step("task_add", {"text": "a\x01b"})


def test_control_tab_and_newline_still_allowed():
    plan = _step("task_add", {"text": "line one\nline two\tend"})
    assert plan[0]["args"]["text"] == "line one\nline two\tend"


def test_control_ordinary_unicode_allowed():
    plan = _step("task_add", {"text": "Türkçe görev ışığı"})
    assert plan[0]["args"]["text"] == "Türkçe görev ışığı"


def test_control_valid_calculator_plan_unchanged():
    plan = _step("calculator", {"expression": "2 + 3 * 4"})
    assert plan == [{"tool": "calculator",
                     "args": {"expression": "2 + 3 * 4"}}]


def test_control_valid_planner_prompt_unchanged():
    prompt = planner_prompt("  summarize docs  ")
    assert "summarize docs" in prompt
    assert "constrained tool planner" in prompt


def test_control_non_string_and_empty_text_still_rejected():
    with pytest.raises(ToolPlanError, match="must be a string"):
        _step("calculator", {"expression": 123})
    with pytest.raises(ToolPlanError, match="required"):
        _step("calculator", {"expression": "   "})
