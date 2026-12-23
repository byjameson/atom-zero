"""Hidden tests for doc_ingest._HTMLBlocks.handle_starttag skip handling.

Defect: handle_starttag incremented the skip counter for script/style/noscript/
svg but did not return, so nested heading or block/br start tags inside a skip
region still flushed the current paragraph buffer. Visible text around an
inline <svg> or <noscript> was split into separate blocks, and headings inside
those skip regions could disturb parser state.
"""
from __future__ import annotations

from atomzero.doc_ingest import extract_bytes


def _extract(html: str) -> dict:
    return extract_bytes("page.html", html.encode("utf-8"))


def _texts(html: str) -> list[str]:
    return [block["text"] for block in _extract(html)["blocks"]]


def test_heading_inside_svg_does_not_split_paragraph():
    html = "<p>Before <svg><h1>Icon</h1></svg>after</p>"
    assert _texts(html) == ["Before after"]


def test_heading_inside_noscript_does_not_split_paragraph():
    html = "<p>Hello <noscript><h2>Menu</h2></noscript>world</p>"
    assert _texts(html) == ["Hello world"]


def test_br_inside_svg_does_not_split_paragraph():
    html = "<p>Line one <svg><br></svg>line two</p>"
    assert _texts(html) == ["Line one line two"]


def test_nested_skip_tags_do_not_split_paragraph():
    html = "<p>A <svg><noscript><h1>Icon</h1></noscript></svg>B</p>"
    assert _texts(html) == ["A B"]


def test_multiple_skip_headings_do_not_split_paragraph():
    html = ("<p>Alpha <svg><h1>I</h1></svg> beta "
            "<noscript><h2>M</h2></noscript> gamma</p>")
    assert _texts(html) == ["Alpha beta gamma"]


def test_skip_content_stays_hidden_and_visible_text_kept():
    assert _texts("<p>A<noscript>hidden</noscript>B</p>") == ["AB"]
    assert _texts("<p>A<svg><desc>ignored</desc></svg>B</p>") == ["AB"]


def test_visible_headings_and_sections_still_work():
    extracted = _extract("<h1>Warranty</h1><p>The code is W-7781.</p>")
    assert [block["section"] for block in extracted["blocks"]] == [
        "Warranty"]
    assert [block["text"] for block in extracted["blocks"]] == [
        "The code is W-7781."]


def test_svg_title_still_does_not_pollute_title():
    html = ("<html><head><title>Real</title></head><body>"
            "<p>A <svg><title>icon</title></svg>B</p></body></html>")
    extracted = _extract(html)
    assert extracted["title"] == "Real"
    assert [block["text"] for block in extracted["blocks"]] == ["A B"]


def test_visible_blocks_around_svg_still_split():
    html = "<p>One</p><svg><h1>Icon</h1></svg><p>Two</p>"
    assert _texts(html) == ["One", "Two"]
