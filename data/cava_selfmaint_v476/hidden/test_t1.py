"""Hidden audit79 tests: doc_ingest _HTMLBlocks.handle_data skip title leak.

Target: atomzero/doc_ingest.py::_HTMLBlocks.handle_data. handle_data checks
_in_title before _skip, so text of skipped tags (script/style/noscript/svg)
nested inside <title> leaks into the document title. Skipped content must be
ignored even inside a title; normal title/body/heading extraction unchanged.
"""
from __future__ import annotations

from atomzero.doc_ingest import _HTMLBlocks, extract_bytes


def _extract(html: str):
    return extract_bytes("p.html", html.encode("utf-8"))


# ---------------------------------------------------------------- defects

def test_defect_script_inside_title_not_added():
    res = _extract("<title>Good<script>evil()</script>End</title><p>Body</p>")
    assert res["title"] == "GoodEnd"
    assert [b["text"] for b in res["blocks"]] == ["Body"]


def test_defect_style_inside_title_not_added():
    res = _extract(
        "<title>Report<style>body{display:none}</style>2026</title><p>Text</p>")
    assert res["title"] == "Report2026"
    assert [b["text"] for b in res["blocks"]] == ["Text"]


def test_defect_noscript_inside_title_not_added():
    res = _extract(
        "<title>A<noscript>enable js</noscript>B</title><p>Text</p>")
    assert res["title"] == "AB"
    assert [b["text"] for b in res["blocks"]] == ["Text"]


def test_defect_svg_inside_title_not_added():
    res = _extract("<title>A<svg>vector</svg>B</title><p>Text</p>")
    assert res["title"] == "AB"
    assert [b["text"] for b in res["blocks"]] == ["Text"]


def test_defect_multiple_skipped_regions_direct_parser():
    parser = _HTMLBlocks()
    parser.feed(
        "<title>One<script>x()</script>Two<style>y{}</style>Three</title>")
    parser.close()
    title, blocks = parser.finish()
    assert title == "OneTwoThree"
    assert blocks == []


# ---------------------------------------------------------------- controls

def test_control_plain_title_and_paragraph_unchanged():
    res = _extract("<title>Hello World</title><p>Body text</p>")
    assert res["title"] == "Hello World"
    assert [b["text"] for b in res["blocks"]] == ["Body text"]


def test_control_title_entities_unchanged():
    res = _extract("<title>Tom &amp; Jerry</title><p>Body</p>")
    assert res["title"] == "Tom & Jerry"
    assert [b["text"] for b in res["blocks"]] == ["Body"]


def test_control_script_outside_title_skipped_unchanged():
    parser = _HTMLBlocks()
    parser.feed("<script>evil()</script><style>x{}</style><p>Body</p>")
    parser.close()
    title, blocks = parser.finish()
    assert title == ""
    assert [b["text"] for b in blocks] == ["Body"]


def test_control_heading_and_section_unchanged():
    res = _extract("<title>T</title><h1>Heading</h1><p>Body</p>")
    assert res["title"] == "T"
    assert [b["text"] for b in res["blocks"]] == ["Body"]
    assert res["blocks"][0]["section"] == "Heading"


def test_control_inline_markup_unchanged():
    res = _extract("<title>T</title><p>Hello <b>World</b></p>")
    assert res["title"] == "T"
    assert [b["text"] for b in res["blocks"]] == ["Hello World"]
