"""Hidden tests for version_diff.split_blocks line splitting."""
from __future__ import annotations

import pytest

from atomzero.version_diff import split_blocks


@pytest.mark.parametrize("sep", ["\u2028", "\u2029", "\u0085"])
def test_unicode_line_separator_inside_block_is_preserved(sep):
    text = "left" + sep + "right"
    assert split_blocks(text) == [text]


def test_unicode_separator_inside_multiple_paragraphs_is_preserved():
    sep = "\u2028"
    text = "first" + sep + "second\n\nthird"
    assert split_blocks(text) == ["first" + sep + "second", "third"]


def test_control_normal_paragraphs_and_whitespace_normalized():
    text = "alpha   beta\n\n gamma\t delta \n\n\nomega"
    assert split_blocks(text) == ["alpha beta", "gamma delta", "omega"]


def test_control_crlf_and_cr_line_endings_still_split():
    assert split_blocks("one\r\n\r\ntwo") == ["one", "two"]
    assert split_blocks("one\r\r two") == ["one", "two"]


def test_control_empty_and_invalid_inputs_unchanged():
    assert split_blocks("") == []
    assert split_blocks("  \n\n  ") == []
    with pytest.raises(ValueError):
        split_blocks(None)
