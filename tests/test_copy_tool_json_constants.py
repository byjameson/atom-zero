"""Hidden tests for copy_tool.parse_rendered strict JSON constants."""
from __future__ import annotations

import pytest

from atomzero.copy_tool import parse_rendered


@pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity"])
def test_parse_rendered_rejects_nonstandard_json_constants(constant):
    with pytest.raises(ValueError, match="invalid JSON"):
        parse_rendered('{"a": ' + constant + "}", fmt="json")


def test_parse_rendered_rejects_nested_json_constants():
    with pytest.raises(ValueError, match="invalid JSON"):
        parse_rendered('{"a": {"b": [1, NaN]}}', fmt="json")


def test_parse_rendered_rejects_negative_infinity_inside_list():
    with pytest.raises(ValueError, match="invalid JSON"):
        parse_rendered('{"values": [1, -Infinity]}', fmt="json")


def test_control_valid_json_still_parses():
    assert parse_rendered(
        '{"a": 1, "b": "ok", "c": true, "d": null, "e": [2.5]}',
        fmt="json") == {
            "a": 1, "b": "ok", "c": True, "d": None, "e": [2.5]}


def test_control_duplicate_and_non_object_json_still_rejected():
    with pytest.raises(ValueError, match="duplicate JSON key"):
        parse_rendered('{"a": 1, "a": 2}', fmt="json")
    with pytest.raises(ValueError, match="must be an object"):
        parse_rendered("[1, 2]", fmt="json")


def test_control_malformed_json_still_rejected():
    with pytest.raises(ValueError, match="invalid JSON"):
        parse_rendered("{not json", fmt="json")


def test_control_kv_and_yaml_parsing_unchanged():
    assert parse_rendered("a=1;b=two words", fmt="kv") == {
        "a": "1", "b": "two words"}
    assert parse_rendered("a: 1\nb: two words", fmt="yaml") == {
        "a": "1", "b": "two words"}


def test_control_json_escaped_strings_and_finite_numbers_unchanged():
    parsed = parse_rendered(
        '{"text": "line\\nnext", "n": -3, "f": 0.25}', fmt="json")
    assert parsed == {"text": "line\nnext", "n": -3, "f": 0.25}
