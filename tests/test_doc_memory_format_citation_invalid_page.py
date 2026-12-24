"""Hidden audit82 tests: doc_memory.format_citation invalid page values.

Target: atomzero/doc_memory.py::format_citation. The page check only excludes
None and "", so False/True/0/negative ints/strings are interpolated literally
into "(p. ...)". Only positive ints (excluding bool) and ASCII decimal digit
strings normalized to positive ints may render a page; other page values are
omitted without raising.
"""
from __future__ import annotations

from atomzero.doc_memory import format_citation


# ---------------------------------------------------------------- defects

def test_defect_false_and_true_pages_not_rendered():
    assert format_citation({"source": "doc.md", "page": False}) == "doc.md"
    assert format_citation({"source": "doc.md", "page": True}) == "doc.md"


def test_defect_zero_and_negative_pages_not_rendered():
    assert format_citation({"source": "doc.md", "page": 0}) == "doc.md"
    assert format_citation({"source": "doc.md", "page": -1}) == "doc.md"
    assert format_citation({"source": "doc.md", "page": -99}) == "doc.md"


def test_defect_non_numeric_strings_not_rendered():
    assert format_citation({"source": "doc.md", "page": "bad"}) == "doc.md"
    assert format_citation({"source": "doc.md", "page": " "}) == "doc.md"
    assert format_citation({"source": "doc.md", "page": "2.5"}) == "doc.md"


def test_defect_non_ascii_digits_not_rendered():
    assert format_citation({"source": "doc.md", "page": "\u00b2"}) == "doc.md"
    assert format_citation({"source": "doc.md", "page": "\u0662"}) == "doc.md"


def test_defect_non_int_objects_not_rendered():
    for page in (2.0, [2], {"page": 2}, object()):
        assert format_citation({"source": "doc.md", "page": page}) == "doc.md"


def test_defect_section_preserved_when_page_invalid():
    hit = {"source": "doc.md", "page": False, "section": "Intro"}
    assert format_citation(hit) == "doc.md [Intro]"


# ---------------------------------------------------------------- controls

def test_valid_positive_int_page_rendered():
    assert format_citation({"source": "doc.md", "page": 2}) == "doc.md (p. 2)"


def test_valid_ascii_digit_string_normalized():
    assert format_citation({"source": "doc.md", "page": "2"}) == "doc.md (p. 2)"
    assert format_citation({"source": "doc.md", "page": " 3 "}) == "doc.md (p. 3)"


def test_none_and_empty_page_omitted():
    assert format_citation({"source": "doc.md", "page": None}) == "doc.md"
    assert format_citation({"source": "doc.md", "page": ""}) == "doc.md"
    assert format_citation({"source": "doc.md"}) == "doc.md"


def test_source_url_precedence_with_valid_page():
    hit = {"source": "doc.md", "source_url": "https://example.test/x",
           "page": 4, "section": "Intro"}
    assert format_citation(hit) == "https://example.test/x (p. 4) [Intro]"


def test_section_label_preserved_with_valid_page():
    hit = {"source": "doc.md", "page": 2, "section": "  Intro  "}
    assert format_citation(hit) == "doc.md (p. 2) [Intro]"


def test_input_hit_not_mutated():
    hit = {"source": "doc.md", "page": "2", "section": "Intro"}
    before = dict(hit)
    assert format_citation(hit) == "doc.md (p. 2) [Intro]"
    assert hit == before
