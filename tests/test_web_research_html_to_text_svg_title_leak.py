"""Hidden tests for web_research.html_to_text skipped-element title leak.

Defect: _Text.handle_starttag increments _skip for script/style/noscript/svg
but still sets _in_title for a <title> start tag inside one of those skipped
elements. Inline SVG icons commonly contain <title> labels, so the page title
is polluted (e.g. "Page TitleIcon Title"). Only the document <title> outside
skipped elements should be returned.
"""
from __future__ import annotations

from atomzero.web_research import html_to_text


def test_page_title_not_polluted_by_inline_svg_title():
    html = (
        "<html><head><title>Page Title</title></head><body>"
        "<svg><title>Icon Title</title></svg><p>Body</p></body></html>"
    )
    title, text = html_to_text(html)
    assert title == "Page Title"
    assert text == "Body"


def test_svg_title_before_page_title_is_ignored():
    html = (
        "<svg><title>Icon</title></svg>"
        "<title>Page Title</title><p>Body</p>"
    )
    title, text = html_to_text(html)
    assert title == "Page Title"
    assert text == "Body"


def test_multiple_svg_titles_are_ignored():
    html = (
        "<title>Page</title>"
        "<svg><title>One</title><title>Two</title></svg>"
        "<p>Body</p>"
    )
    assert html_to_text(html) == ("Page", "Body")


def test_svg_only_title_returns_empty_title():
    html = "<svg><title>Icon</title></svg><p>Body</p>"
    assert html_to_text(html) == ("", "Body")


def test_noscript_title_is_ignored():
    html = (
        "<title>Page</title><noscript><title>Enable JS</title></noscript>"
        "<p>Body</p>"
    )
    assert html_to_text(html) == ("Page", "Body")


def test_uppercase_svg_title_is_ignored():
    html = (
        "<SVG><TITLE>Icon</TITLE></SVG>"
        "<title>Page</title><p>Body</p>"
    )
    assert html_to_text(html) == ("Page", "Body")


def test_svg_title_and_svg_text_are_not_in_body():
    html = (
        "<title>Page</title>"
        "<svg><title>Icon</title><text>Graphic label</text></svg>"
        "<p>Body</p>"
    )
    assert html_to_text(html) == ("Page", "Body")


def test_control_normal_title_and_inline_body_markup():
    title, text = html_to_text(
        "<html><title>T</title><body><p>Hello <b>world</b></p></body></html>"
    )
    assert title == "T"
    assert "Hello" in text and "world" in text


def test_control_multiple_block_elements_are_joined():
    html = "<p>One</p><p>Two</p>"
    assert html_to_text(html) == ("", "One\n\nTwo")


def test_control_title_entities_and_whitespace_are_normalized():
    html = "<title>  A &amp; B  </title><p>Body</p>"
    assert html_to_text(html) == ("A & B", "Body")


def test_control_missing_title_returns_empty_title():
    html = "<html><body><p>No title here</p></body></html>"
    assert html_to_text(html) == ("", "No title here")


def test_control_script_and_style_are_skipped():
    html = (
        "<script>var secret = 1;</script>"
        "<style>p { color: red; }</style><p>Body</p>"
    )
    assert html_to_text(html) == ("", "Body")


def test_control_svg_text_is_skipped_with_page_title():
    html = (
        "<title>Page</title>"
        "<svg><text>Icon text</text></svg><p>Body</p>"
    )
    assert html_to_text(html) == ("Page", "Body")


def test_control_empty_html_returns_empty_pair():
    assert html_to_text("") == ("", "")


def test_control_body_whitespace_is_collapsed_per_data_chunk():
    html = "<p>Hello    world\n again</p>"
    assert html_to_text(html) == ("", "Hello world again")
