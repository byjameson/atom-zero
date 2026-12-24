"""Hidden audit83 tests: doc_ingest._HTMLBlocks.finish unclosed heading.

Target: atomzero/doc_ingest.py::_HTMLBlocks.finish. Heading text is buffered in
_heading_parts and only committed on a closing tag; an unclosed heading at EOF
is dropped by finish(), so heading-only HTML raises DocumentExtractError and a
trailing heading disappears. finish() must commit an unclosed heading like the
closed equivalent; closed/empty/regular controls stay unchanged.
"""
from __future__ import annotations

import pytest

from atomzero.doc_ingest import DocumentExtractError, _HTMLBlocks, extract_bytes


def _finish(html):
    parser = _HTMLBlocks()
    parser.feed(html)
    parser.close()
    return parser.finish()


# ---------------------------------------------------------------- defects

def test_defect_unclosed_h1_heading_emitted():
    assert _finish("<h1>Intro") == (
        "", [{"text": "Intro", "page": None, "section": "Intro"}])


def test_defect_unclosed_h2_whitespace_normalized():
    assert _finish("<h2>  Spaced   Heading  ") == (
        "", [{"text": "Spaced Heading", "page": None,
              "section": "Spaced Heading"}])


def test_defect_heading_only_unclosed_extracts_without_error():
    result = extract_bytes("p.html", b"<h1>Intro")
    assert result["blocks"] == [
        {"text": "Intro", "page": None, "section": "Intro"}]


def test_defect_unclosed_heading_only_not_extract_error():
    result = extract_bytes("p.html", b"<h3>Only heading")
    assert [b["text"] for b in result["blocks"]] == ["Only heading"]
    assert result["blocks"][0]["section"] == "Only heading"


def test_defect_unclosed_heading_with_inline_markup():
    assert _finish("<h1>A <em>B</em>") == (
        "", [{"text": "A B", "page": None, "section": "A B"}])


def test_defect_unclosed_trailing_heading_matches_closed():
    unclosed = _finish("<p>Body</p><h2>Tail")
    closed = _finish("<p>Body</p><h2>Tail</h2>")
    assert unclosed == closed


def test_defect_title_and_unclosed_heading_together():
    title, blocks = _finish("<title>T</title><h1>Head")
    assert title == "T"
    assert blocks == [{"text": "Head", "page": None, "section": "Head"}]


# ---------------------------------------------------------------- controls

def test_closed_heading_only_unchanged():
    assert _finish("<h1>Only heading</h1>") == (
        "", [{"text": "Only heading", "page": None,
              "section": "Only heading"}])


def test_closed_headings_with_paragraphs_unchanged():
    assert _finish("<h2>Sec</h2><p>Body</p>") == (
        "", [{"text": "Body", "page": None, "section": "Sec"}])


def test_whitespace_only_unclosed_heading_no_block():
    assert _finish("<h1>   ") == ("", [])
    with pytest.raises(DocumentExtractError):
        extract_bytes("empty.html", b"<h1>   ")


def test_empty_html_unchanged():
    assert _finish("") == ("", [])


def test_skipped_element_and_unclosed_heading_control():
    title, blocks = _finish("<title>Page</title><script>bad()</script><h2>End")
    assert title == "Page"
    assert blocks == [{"text": "End", "page": None, "section": "End"}]
