"""Hidden audit82 tests: web_research._Text.handle_data skip leak into title.

Target: atomzero/web_research.py::_Text.handle_data. data is appended to the
title before checking _skip, so script/style/noscript/svg text nested inside
<title> leaks into the title. Skipped elements must be dropped first; normal
titles, body text, skipped body elements, inline markup and empty input stay
unchanged.
"""
from __future__ import annotations

from atomzero.web_research import html_to_text


# ---------------------------------------------------------------- defects

def test_defect_svg_inside_title_dropped():
    html = "<title>Good<svg>bad</svg>More</title><p>x</p>"
    assert html_to_text(html) == ("GoodMore", "x")


def test_defect_script_inside_title_dropped():
    html = "<title>Good<script>evil()</script>End</title><p>x</p>"
    assert html_to_text(html) == ("GoodEnd", "x")


def test_defect_style_inside_title_dropped():
    html = "<title>A<style>x{}</style>B</title><p>x</p>"
    assert html_to_text(html) == ("AB", "x")


def test_defect_noscript_inside_title_dropped():
    assert html_to_text("<title>A<noscript>js</noscript>B</title>") == (
        "AB", "")


def test_defect_multiple_skipped_regions_inside_title():
    html = ("<title>A<script>one()</script>B<svg><script>two()</script></svg>"
            "C<style>s</style>D</title>")
    assert html_to_text(html) == ("ABCD", "")


def test_defect_uppercase_skipped_tags_inside_title():
    assert html_to_text("<title>X<SCRIPT>bad()</SCRIPT>Y</title>") == (
        "XY", "")


def test_defect_skipped_tag_inside_title_with_body():
    html = ("<title>Good<script>bad()</script>Title</title>"
            "<p>Body text</p>")
    assert html_to_text(html) == ("GoodTitle", "Body text")


# ---------------------------------------------------------------- controls

def test_normal_title_and_body_unchanged():
    html = "<title>Hello &amp; World</title><p>Body</p>"
    assert html_to_text(html) == ("Hello & World", "Body")


def test_svg_title_then_page_title_unchanged():
    html = "<svg><title>Icon</title></svg><title>Page</title><p>Body</p>"
    assert html_to_text(html) == ("Page", "Body")


def test_body_skipped_elements_still_dropped():
    html = "<title>T</title><p>a</p><script>bad</script><p>b</p>"
    assert html_to_text(html) == ("T", "a\n\nb")


def test_inline_markup_inside_title_unchanged():
    html = "<title>Hello <b>Bold</b></title>"
    assert html_to_text(html) == ("Hello Bold", "")


def test_empty_html_unchanged():
    assert html_to_text("") == ("", "")
