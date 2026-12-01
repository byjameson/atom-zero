"""Corpus v5 filters: natural-text quality gate and cleaning."""

from __future__ import annotations

from research.make_corpus_v5 import clean, quality_ok


GOOD = (
    "The river rises every spring when the mountain snow melts. "
    "Farmers along the valley watch the water level and move their animals "
    "to higher ground before the flood reaches the fields. "
    "This cycle has shaped the towns for generations, and the annual "
    "preparations are part of local life. "
)


def test_clean_normalizes_line_endings() -> None:
    text = "first line\r\nsecond line\rthird line\n"
    assert clean(text) == "first line\nsecond line\nthird line"


def test_clean_strips_trailing_spaces_per_line() -> None:
    assert clean("  keep indent   \nnext\t\t\n") == "  keep indent\nnext"


def test_quality_ok_accepts_natural_paragraph() -> None:
    assert quality_ok(GOOD, min_chars=200)


def test_quality_ok_rejects_short_text() -> None:
    assert not quality_ok("Too short to train on.", min_chars=200)


def test_quality_ok_rejects_non_ascii_heavy_text() -> None:
    text = ("Bu metin neredeyse tamamen ASCII disi karakterlerden olusuyor. " * 8)
    assert not quality_ok(text, min_chars=200)


def test_quality_ok_rejects_repetition() -> None:
    text = ("the same words over and over again " * 20)
    assert not quality_ok(text, min_chars=200)


def test_quality_ok_rejects_url_spam() -> None:
    text = GOOD + " http://a.example http://b.example http://c.example " \
        "http://d.example http://e.example"
    assert not quality_ok(text, min_chars=200)
