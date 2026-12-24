"""Hidden audit74 tests: tool_planner.propose_plan deep provider JSON.

Target: atomzero/tool_planner.py::propose_plan(). _extract_json calls
json.JSONDecoder().raw_decode whose RecursionError is not wrapped; a provider
returning deeply nested JSON text raises RecursionError across the untrusted
provider boundary instead of ToolPlanError. Deep JSON text must raise
ToolPlanError (fail closed); valid plans, unknown tools/extra fields, invalid
JSON, non-callable/non-text providers and direct nested objects stay
unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import pytest

from atomzero.tool_planner import ToolPlanError, propose_plan

DEEP_ARRAY = "[" * 1200 + "]" * 1200
DEEP_OBJECT = '{"a":' * 1200 + "1" + "}" * 1200


def _provider(payload):
    return lambda _prompt: payload


# ---------------------------------------------------------------- defects

def test_defect_deep_array_json_text_raises_tool_plan_error():
    with pytest.raises(ToolPlanError):
        propose_plan(_provider(DEEP_ARRAY), "time")


def test_defect_deep_object_json_text_raises_tool_plan_error():
    with pytest.raises(ToolPlanError):
        propose_plan(_provider(DEEP_OBJECT), "time")


def test_defect_deep_json_embedded_in_prose_raises_tool_plan_error():
    with pytest.raises(ToolPlanError):
        propose_plan(_provider("Here is the plan: " + DEEP_OBJECT), "time")
    with pytest.raises(ToolPlanError):
        propose_plan(_provider("prefix text " + DEEP_ARRAY + " suffix"), "time")


def test_defect_deep_steps_array_in_plan_text_raises_tool_plan_error():
    payload = '{"steps": ' + DEEP_ARRAY + "}"
    with pytest.raises(ToolPlanError):
        propose_plan(_provider(payload), "time")


def test_defect_deep_provider_text_never_leaks_recursion_error():
    for payload in (DEEP_ARRAY, DEEP_OBJECT, "x " + DEEP_ARRAY):
        try:
            propose_plan(_provider(payload), "time")
        except ToolPlanError:
            pass
        except RecursionError:
            pytest.fail("RecursionError leaked across the provider boundary")


# ---------------------------------------------------------------- controls

def test_control_valid_fenced_plan_and_prose_plan_unchanged():
    fenced = _provider('```json\n{"steps": [{"tool": "time"}]}\n```')
    assert propose_plan(fenced, "what time is it?") == [
        {"tool": "time", "args": {}}]
    prose = _provider(
        'Sure: ' + '{"steps": [{"tool": "calculator", '
        '"args": {"expression": "2+3"}}]}' + ' done')
    assert propose_plan(prose, "calculate") == [
        {"tool": "calculator", "args": {"expression": "2+3"}}]
    direct = _provider({"steps": [{"tool": "search_docs",
                                   "args": {"query": "launch"}}]})
    assert propose_plan(direct, "find docs") == [
        {"tool": "search_docs", "args": {"query": "launch"}}]


def test_control_unknown_tools_and_extra_fields_still_rejected():
    for payload in (
            '{"steps": [{"tool": "shell", "args": {"cmd": "dir"}}]}',
            '{"steps": [{"tool": "time"}], "confirm": true}',
            '{"steps": [{"tool": "time", "force": true}]}'):
        with pytest.raises(ToolPlanError):
            propose_plan(_provider(payload), "run")


def test_control_invalid_provider_inputs_still_rejected():
    with pytest.raises(ToolPlanError, match="callable"):
        propose_plan("not callable", "time")
    with pytest.raises(ToolPlanError, match="valid JSON"):
        propose_plan(_provider("no json here"), "time")
    with pytest.raises(ToolPlanError):
        propose_plan(_provider(123), "time")

    def raising(_prompt):
        raise RuntimeError("boom")

    with pytest.raises(ToolPlanError, match="provider failed"):
        propose_plan(raising, "time")


def test_control_direct_nested_python_list_rejected_by_validate():
    nested = []
    for _ in range(1200):
        nested = [nested]
    with pytest.raises(ToolPlanError):
        propose_plan(_provider(nested), "time")


def test_control_empty_and_overlong_steps_still_rejected():
    for payload in ('{"steps": []}',
                    '{"steps": [{"tool": "time"}, {"tool": "time"}, '
                    '{"tool": "time"}, {"tool": "time"}]}',
                    '{"steps": "time"}'):
        with pytest.raises(ToolPlanError):
            propose_plan(_provider(payload), "time")


def test_control_provider_recursion_error_already_wrapped():
    def raising(_prompt):
        raise RecursionError("deep")

    with pytest.raises(ToolPlanError, match="provider failed"):
        propose_plan(raising, "time")
