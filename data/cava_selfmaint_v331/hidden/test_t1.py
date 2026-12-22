"""Hidden tests for tool_planner._extract_json nested plan bypass.

Defect: _extract_json scans every '{'/'[' character in the provider string,
including characters inside an already-decoded JSON value. A payload such as
``{"outer": {"steps": [{"tool": "time"}]}}`` therefore returns the nested
``steps`` object, and propose_plan accepts it even though the provider output
has an extra top-level field. The contract requires a provider plan object to
contain only the top-level 'steps' key.
"""
from __future__ import annotations

import pytest

from atomzero.tool_planner import (
    ToolPlanError,
    _extract_json,
    propose_plan,
)


def _provider(payload):
    def call(_prompt):
        return payload
    return call


def test_nested_outer_object_with_steps_is_rejected():
    payload = '{"outer": {"steps": [{"tool": "time"}]}}'
    with pytest.raises(ToolPlanError):
        propose_plan(_provider(payload), "what time is it?")


def test_nested_plan_key_is_rejected():
    payload = (
        '{"plan": {"steps": [{"tool": "calculator", '
        '"args": {"expression": "2+2"}}]}}'
    )
    with pytest.raises(ToolPlanError):
        propose_plan(_provider(payload), "what is 2+2?")


def test_deeply_nested_steps_is_rejected():
    payload = '{"a": {"b": {"steps": [{"tool": "time"}]}}}'
    with pytest.raises(ToolPlanError):
        propose_plan(_provider(payload), "what time is it?")


def test_nested_side_effect_steps_is_rejected():
    payload = (
        '{"wrapper": {"steps": [{"tool": "task_add", '
        '"args": {"text": "buy milk"}}]}}'
    )
    with pytest.raises(ToolPlanError):
        propose_plan(_provider(payload), "add a task")


def test_extract_json_returns_outer_object_not_nested_steps():
    payload = '{"outer": {"steps": [{"tool": "time"}]}}'
    assert _extract_json(payload) == {
        "outer": {"steps": [{"tool": "time"}]}}


def test_extract_json_does_not_descend_into_decoded_list():
    payload = '[{"steps": [{"tool": "time"}]}]'
    assert _extract_json(payload) == [{"steps": [{"tool": "time"}]}]


def test_propose_plan_rejects_list_wrapped_steps():
    payload = '[{"steps": [{"tool": "time"}]}]'
    with pytest.raises(ToolPlanError):
        propose_plan(_provider(payload), "what time is it?")


def test_control_top_level_plan_still_parses():
    payload = '{"steps": [{"tool": "time"}]}'
    assert propose_plan(_provider(payload), "what time is it?") == [
        {"tool": "time", "args": {}}]


def test_control_extra_top_level_field_still_rejected():
    payload = '{"steps": [{"tool": "time"}], "confirm": true}'
    with pytest.raises(ToolPlanError):
        propose_plan(_provider(payload), "what time is it?")


def test_control_prose_with_earlier_fragment_still_finds_plan():
    payload = 'Call time() with {} then: {"steps": [{"tool": "time"}]}'
    assert propose_plan(_provider(payload), "what time is it?") == [
        {"tool": "time", "args": {}}]


def test_control_fenced_json_still_parses():
    payload = (
        '```json\n{"steps": [{"tool": "calculator", '
        '"args": {"expression": "2 + 3"}}]}\n```'
    )
    assert propose_plan(_provider(payload), "what is 2+3?") == [
        {"tool": "calculator", "args": {"expression": "2 + 3"}}]


def test_control_provider_dict_and_list_inputs():
    dict_payload = {"steps": [{"tool": "time"}]}
    list_payload = [{"tool": "time"}]
    assert _extract_json(dict_payload) == dict_payload
    assert _extract_json(list_payload) == list_payload
    assert propose_plan(_provider(dict_payload), "what time?") == [
        {"tool": "time", "args": {}}]
    assert propose_plan(_provider(list_payload), "what time?") == [
        {"tool": "time", "args": {}}]


def test_control_plain_list_of_steps_still_parses():
    payload = '[{"tool": "time"}, {"tool": "time"}]'
    assert propose_plan(_provider(payload), "twice") == [
        {"tool": "time", "args": {}}, {"tool": "time", "args": {}}]


def test_control_nested_object_without_steps_returns_outer():
    payload = '{"a": {"b": 1}}'
    assert _extract_json(payload) == {"a": {"b": 1}}


def test_control_no_json_non_string_and_provider_error():
    with pytest.raises(ToolPlanError):
        _extract_json("not json at all")
    with pytest.raises(ToolPlanError):
        _extract_json(123)
    with pytest.raises(ToolPlanError):
        propose_plan(_provider("not json"), "what time?")

    def broken(_prompt):
        raise RuntimeError("provider down")

    with pytest.raises(ToolPlanError):
        propose_plan(broken, "what time?")
