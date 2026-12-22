"""Hidden tests for memory_extractor._first_json_array prose brackets.

Defect: _first_json_array only tried the first "[" in the text. A prose
bracketed note such as ``[as requested]`` before a valid JSON array made
raw_decode fail on that bracket and the function returned None, so
parse_proposals silently dropped valid model proposals.
"""
from __future__ import annotations

import json

from atomzero.memory_extractor import _first_json_array, parse_proposals


def test_first_json_array_skips_prose_bracket_before_array():
    raw = ('Here is the list [as requested]:\n'
           '[{"type": "fact", "value": "x", "confidence": 0.9}]')
    assert _first_json_array(raw) == (
        '[{"type": "fact", "value": "x", "confidence": 0.9}]')


def test_parse_proposals_with_bracket_note_and_fence():
    raw = ('Use [the schema] below:\n```json\n'
           '[{"type": "task", "value": "ship it", "confidence": 0.9}]\n```')
    assert parse_proposals(raw) == [
        {"type": "task", "value": "ship it", "confidence": 0.9}]


def test_first_json_array_skips_multiple_invalid_brackets():
    raw = 'Notes [1st] and [second] then [{"a": 1}]'
    assert _first_json_array(raw) == '[{"a": 1}]'


def test_parse_proposals_skips_invalid_bracket_in_prose():
    raw = ('Draft [note]: [{"type": "decision", '
           '"value": "Use local only", "confidence": 0.8}]')
    assert parse_proposals(raw) == [
        {"type": "decision", "value": "Use local only", "confidence": 0.8}]


def test_first_json_array_prose_bracket_before_fenced_json():
    raw = 'Reply format [JSON]:\n```json\n[{"a": 2}]\n```'
    assert _first_json_array(raw) == '[{"a": 2}]'


def test_parse_proposals_skips_bracket_note_before_unfenced_array():
    raw = ('Answer [see below]: [{"type": "constraint", '
           '"value": "No paid GPUs", "confidence": 1.0}]')
    assert parse_proposals(raw) == [
        {"type": "constraint", "value": "No paid GPUs", "confidence": 1.0}]


def test_control_plain_array_unchanged():
    raw = '[{"type": "task", "value": "upload", "confidence": 0.5}]'
    assert _first_json_array(raw) == raw
    assert parse_proposals(raw) == [
        {"type": "task", "value": "upload", "confidence": 0.5}]


def test_control_fenced_json_still_parsed():
    assert _first_json_array('```json\n[{"a": 1}]\n```') == '[{"a": 1}]'
    assert _first_json_array("```\n[1, 2]\n```") == "[1, 2]"


def test_control_leading_text_without_brackets():
    raw = ('Here are the records:\n```json\n'
           '[{"type": "decision", "value": "We will launch on Monday", '
           '"confidence": 0.7}]\n```')
    rows = parse_proposals(raw)
    assert len(rows) == 1
    assert rows[0]["type"] == "decision"


def test_control_trailing_text_after_array():
    assert _first_json_array("Result: [1, 2] thanks") == "[1, 2]"


def test_control_malformed_output_fails_closed():
    assert parse_proposals("not json") == []
    assert parse_proposals('{"type": "task", "value": "x"}') == []
    assert parse_proposals("[") == []
    assert parse_proposals("") == []


def test_control_deep_nested_brackets_fail_closed():
    assert parse_proposals("[" * 2000 + "]" * 2000) == []


def test_control_huge_integer_array_fails_closed():
    assert parse_proposals("[1" + "0" * 5000 + "]") == []


def test_control_inner_brackets_inside_json_strings_are_kept():
    raw = ('[{"type": "fact", "value": "uses [brackets] safely", '
           '"confidence": 0.5}]')
    assert _first_json_array(raw) == raw
    assert parse_proposals(raw) == [
        {"type": "fact", "value": "uses [brackets] safely",
         "confidence": 0.5}]


def test_control_first_valid_array_still_wins():
    assert _first_json_array("[1] [2]") == "[1]"
    assert json.loads(_first_json_array('xx [{"a": 1}] yy [{"b": 2}]')) == [
        {"a": 1}]
