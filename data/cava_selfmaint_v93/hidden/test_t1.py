import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.copy_tool import copy_pairs, extract_pairs, parse_rendered


def test_quoted_brackets_in_direct_pairs_are_values():
    text = 'a="x[y]"; b="[1, 2]"; c=3'
    expected = [("a", "x[y]"), ("b", "[1, 2]"), ("c", "3")]
    assert extract_pairs(text) == expected
    rendered = copy_pairs(text, fmt="json")
    assert parse_rendered(rendered, fmt="json") == dict(expected)


def test_escaped_quotes_with_brackets_are_not_bracket_blocks():
    text = r'note="he said \"see [x]\""; n=1'
    assert extract_pairs(text) == [
        ("note", 'he said "see [x]"'), ("n", "1")]


def test_bracket_blocks_and_errors_unchanged():
    assert extract_pairs('[a="x[y]"; b=2]') == [
        ("a", "x[y]"), ("b", "2")]
    assert extract_pairs("Use [a=1; b=2] and [c=3]") == [
        ("a", "1"), ("b", "2"), ("c", "3")]
    for text, message in (
        ("[nothing here]", "inside brackets"),
        ("[a=1", "unclosed"),
        ("[a=[1]]", "nested"),
    ):
        with pytest.raises(ValueError, match=message):
            extract_pairs(text)
