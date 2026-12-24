"""Hidden audit72 tests: instruction_repair._json_repairs deep recursion.

Target: atomzero/instruction_repair.py::_json_repairs(). decoder.raw_decode
and json.dumps run inside try/except (ValueError, TypeError) only; deeply
nested JSON objects raise RecursionError on decode (depth ~2000) or encode
(depth ~995), escaping repair_candidates instead of skipping malformed
candidates. Deep candidates must be skipped (no partial/inner repairs) while
shallow extraction, dedup and controls stay unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import json

from atomzero.instruction_repair import _json_repairs, repair_candidates


def _deep_key_object(depth: int, key: str = "a") -> str:
    return ("{\"" + key + "\":") * depth + "1" + "}" * depth


# ---------------------------------------------------------------- defects

def test_defect_depth_2000_returns_empty():
    deep = _deep_key_object(2000)
    assert _json_repairs([deep], ["a"]) == []


def test_defect_repair_candidates_depth_2000_returns_originals():
    deep = _deep_key_object(2000)
    assert repair_candidates(
        "", ("json_keys", {"keys": ["a"]}), [deep]) == [deep]


def test_defect_depth_995_encode_recursion_returns_empty():
    deep = _deep_key_object(995)
    assert _json_repairs([deep], ["a"]) == []


def test_defect_deep_key_at_every_level_no_partial_repair():
    deep = _deep_key_object(1200, key="a")
    assert _json_repairs([deep + " "], ["a"]) == []


def test_defect_deep_candidate_does_not_stop_later_answers():
    deep = _deep_key_object(1500)
    shallow = 'noise {"a": 1} tail'
    result = _json_repairs([deep, shallow], ["a"])
    assert result == ['{"a": 1}']


def test_defect_deep_prefixed_by_invalid_brace_no_repair():
    text = "{broken " + _deep_key_object(1200)
    assert _json_repairs([text], ["a"]) == []


def test_defect_repair_candidates_mixed_deep_and_shallow():
    deep = _deep_key_object(1200)
    shallow = 'noise {"a": 1} tail'
    result = repair_candidates(
        "", ("json_keys", {"keys": ["a"]}), [deep, shallow])
    assert result == [deep, shallow, '{"a": 1}']


# ---------------------------------------------------------------- controls

def test_control_fenced_shallow_json_extracted():
    text = 'Here it is:\n```json\n{"name": "Core A", "price": 12}\n```'
    assert _json_repairs([text], ["name", "price"]) == [
        '{"name": "Core A", "price": 12}']


def test_control_shallow_nested_braces_case_insensitive_keys():
    text = '{"Name": "Core A", "meta": {"depth": 12}, "Price": 12}'
    assert _json_repairs([text], ["name", "price"]) == [text]


def test_control_invalid_or_missing_key_ignored_and_inputs_not_mutated():
    answers = ['{"a": 1}', '{not json', '{"b": 2}']
    original = list(answers)
    repaired = _json_repairs(answers, ["a"])
    assert repaired == ['{"a": 1}']
    assert answers == original


def test_control_empty_keys_return_empty():
    assert _json_repairs(['{"a": 1}'], []) == []
    assert _json_repairs(['{"a": 1}'], ["   "]) == []


def test_control_moderate_depth_50_still_extracted():
    obj = {"a": 1}
    for _ in range(50):
        obj = {"a": obj}
    text = json.dumps(obj, ensure_ascii=False)
    result = _json_repairs([text], ["a"])
    assert result
    assert result[0] == text
