"""Corpus cleaning must preserve line structure for code and chat data."""
from __future__ import annotations

from research.make_chat_corpus_scaled import clean


def test_clean_preserves_newlines() -> None:
    text = "def add(a, b):\r\n    return a + b\r\n\r\nprint(add(1, 2))\r\n"
    cleaned = clean(text)
    assert "def add(a, b):\n    return a + b\n\nprint(add(1, 2))" == cleaned


def test_clean_strips_trailing_spaces_only() -> None:
    text = "  first line   \n\tsecond line\t\n"
    assert clean(text) == "  first line\n\tsecond line"


def test_clean_handles_empty() -> None:
    assert clean("") == ""
    assert clean(None) == ""
