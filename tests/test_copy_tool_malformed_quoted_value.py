"""Hidden tests for copy_tool malformed quoted values.

Defect: _decode_value only checks that a value starts and ends with the same
quote character. It accepts unescaped interior quotes and trailing characters
after the closing quote (for example a="foo"bar" or a="x" b="y"), silently
folding the extra text into the value instead of rejecting the malformed pair.
"""
from __future__ import annotations

import pytest

from atomzero.copy_tool import copy_pairs, extract_pairs, parse_rendered, render_pairs


@pytest.mark.parametrize("text", [
    'a="foo"bar"',
    'a="x"extra"',
    'a="x" b="y"',
    "a='x'y'",
    "a='x' y='z'",
])
def test_malformed_quoted_value_is_rejected(text):
    with pytest.raises(ValueError):
        extract_pairs(text)


def test_copy_pairs_rejects_malformed_quoted_value():
    with pytest.raises(ValueError):
        copy_pairs('a="foo"bar"', fmt="json")


def test_bracket_block_malformed_quoted_value_is_rejected():
    with pytest.raises(ValueError):
        extract_pairs('[a="x" b="y"]')


def test_control_escaped_quotes_still_parse():
    assert extract_pairs('third="say \\"hi\\""') == [("third", 'say "hi"')]
    assert extract_pairs("third='it\\'s fine'") == [("third", "it's fine")]


def test_control_quoted_separators_still_parse():
    text = '[first="hello world"; second=\'a; b: c\'; third="say \\"hi\\""]'
    assert extract_pairs(text) == [
        ("first", "hello world"),
        ("second", "a; b: c"),
        ("third", 'say "hi"'),
    ]


def test_control_empty_quoted_value_is_preserved():
    assert extract_pairs('a=""') == [("a", "")]
    assert extract_pairs("a=''") == [("a", "")]


def test_control_unquoted_embedded_quote_is_preserved():
    assert extract_pairs('a=foo"bar') == [("a", 'foo"bar')]


def test_control_truly_unterminated_value_still_rejected():
    with pytest.raises(ValueError, match="unterminated"):
        extract_pairs('a="unterminated')
    with pytest.raises(ValueError):
        extract_pairs('a="x""')


def test_control_valid_round_trip_across_formats():
    text = '[first="hello world"; second=\'a; b: c\'; third="say \\"hi\\""]'
    expected = [
        ("first", "hello world"),
        ("second", "a; b: c"),
        ("third", 'say "hi"'),
    ]
    for fmt in ("json", "kv", "yaml"):
        rendered = copy_pairs(text, fmt=fmt)
        assert list(parse_rendered(rendered, fmt=fmt).items()) == expected


def test_control_render_pairs_unchanged():
    assert render_pairs([("a", "x")], fmt="json") == '{"a":"x"}'
    assert render_pairs([("a", "x y")], fmt="yaml") == 'a: x y'
    assert render_pairs([("a", "x: y")], fmt="yaml") == 'a: "x: y"'
