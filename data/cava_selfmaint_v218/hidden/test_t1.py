"""Hidden tests for memory_extractor.parse_proposals non-finite confidence."""
from __future__ import annotations

import math

import pytest

from atomzero.memory_extractor import parse_proposals


def _v217_raw(confidence_literal: str) -> str:
    return ('[{"type":"fact","value":"seed finished",'
            '"confidence":' + confidence_literal + '}]')


@pytest.mark.parametrize("literal", [
    "NaN", "Infinity", "-Infinity", "1e400", "-1e400"])
def test_non_finite_confidence_falls_back_to_default(literal):
    rows = parse_proposals(_v217_raw(literal))
    assert rows == [{
        "type": "fact", "value": "seed finished", "confidence": 0.5}]
    assert math.isfinite(rows[0]["confidence"])


@pytest.mark.parametrize(("literal", "expected"), [
    ("0", 0.0), ("0.5", 0.5), ("0.9", 0.9), ("1", 1.0), ("1.4", 1.0),
    ("-0.4", 0.0), ("10", 1.0),
])
def test_control_finite_confidence_values_unchanged(literal, expected):
    rows = parse_proposals(_v217_raw(literal))
    assert rows[0]["confidence"] == expected


def test_control_bool_and_non_numeric_confidence_fallback_unchanged():
    for literal in ("true", "false", '"NaN"', '"Infinity"', '"bad"', "null",
                    "[]", "{}"):
        rows = parse_proposals(_v217_raw(literal))
        assert rows[0]["confidence"] == 0.5


def test_control_huge_integer_and_max_items_unchanged():
    huge = "1" + "0" * 400
    assert parse_proposals(_v217_raw(huge))[0]["confidence"] == 0.5
    raw = "[" + ",".join(
        '{"type":"task","value":"task' + str(index) + '"}'
        for index in range(10)) + "]"
    assert len(parse_proposals(raw, max_items=3)) == 3
    assert len(parse_proposals(raw)) == 8


def test_control_dedupe_and_closed_schema_unchanged():
    raw = ('[{"type":"emotion","value":"happy"},'
           '{"type":"task","value":"Send invoice","confidence":0.8},'
           '{"type":"task","value":"send invoice","confidence":0.9}]')
    assert parse_proposals(raw) == [{
        "type": "task", "value": "Send invoice", "confidence": 0.8}]
