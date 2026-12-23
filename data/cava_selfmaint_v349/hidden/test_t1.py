"""Hidden tests for copy_tool._normalize_pairs missing key/value handling.

Defect: _normalize_pairs stringified raw_key/raw_value before checking for
missing input, so None was turned into the literal text "None". A pair with a
missing value (("a", None)) or a missing key ((None, "x")) was silently
rendered as {"a": "None"} / {"None": "x"} instead of raising ValueError.
"""
from __future__ import annotations

import pytest

from atomzero.copy_tool import CopyTool, render_pairs


def test_render_pairs_rejects_none_value_json():
    with pytest.raises(ValueError, match="missing value"):
        render_pairs([("a", None)])


def test_render_pairs_rejects_none_key_json():
    with pytest.raises(ValueError, match="missing key"):
        render_pairs([(None, "x")])


@pytest.mark.parametrize("fmt", ["json", "kv", "yaml"])
def test_none_value_is_rejected_in_every_format(fmt):
    with pytest.raises(ValueError, match="missing value"):
        render_pairs([("a", None)], fmt=fmt)


@pytest.mark.parametrize("fmt", ["json", "kv", "yaml"])
def test_none_key_is_rejected_in_every_format(fmt):
    with pytest.raises(ValueError, match="missing key"):
        render_pairs([(None, "x")], fmt=fmt)


def test_copy_tool_render_rejects_none_value():
    with pytest.raises(ValueError, match="missing value"):
        CopyTool("yaml").render([("a", None)])


def test_missing_value_in_later_pair_is_rejected():
    with pytest.raises(ValueError, match="missing value"):
        render_pairs([("a", "1"), ("b", None)])
    with pytest.raises(ValueError, match="missing key"):
        render_pairs([("a", "1"), (None, "2")])


def test_literal_string_none_is_still_a_valid_value():
    assert render_pairs([("a", "None")]) == '{"a":"None"}'
    assert render_pairs([("a", "None")], fmt="kv") == "a=None"


def test_non_none_scalars_still_stringify():
    assert render_pairs([("a", 0)]) == '{"a":"0"}'
    assert render_pairs([("a", 1.5)]) == '{"a":"1.5"}'
    assert render_pairs([("a", True)]) == '{"a":"True"}'


def test_existing_render_error_controls_unchanged():
    with pytest.raises(ValueError, match="missing value"):
        render_pairs([("a", "")])
    with pytest.raises(ValueError, match="no pairs"):
        render_pairs([])
    with pytest.raises(ValueError, match="duplicate key"):
        render_pairs([("a", "1"), ("a", "2")])
