"""Hidden tests for web_research.html_to_text EOF parser flush.

Defect: html_to_text() never called parser.close() after parser.feed(html).
With HTMLParser(convert_charrefs=True), trailing data buffered for an
incomplete character reference at EOF (for example a page truncated after
"&amp", "&" or "&lt") was silently dropped from both the title and body.
Closing the parser flushes that buffered text.
"""
from __future__ import annotations

from atomzero.web_research import html_to_text


def test_incomplete_ampersand_charref_body_text_kept():
    assert html_to_text("<p>Hello &amp") == ("", "Hello &")


def test_incomplete_ampersand_in_title_kept():
    assert html_to_text("<title>Page &amp") == ("Page &", "")


def test_second_block_incomplete_charref_kept():
    assert html_to_text("<p>One</p><p>Two &amp") == (
        "", "One\n\nTwo &")


def test_title_and_body_trailing_incomplete_charrefs_kept():
    assert html_to_text("<title>A &amp</title><p>B &amp") == (
        "A &", "B &")


def test_plain_text_with_incomplete_charref_kept():
    assert html_to_text("Hello &amp") == ("", "Hello &")


def test_control_complete_html_title_and_body_unchanged():
    title, text = html_to_text(
        "<html><title>T</title><body><p>Hello <b>world</b></p></body></html>")
    assert title == "T"
    assert "Hello" in text and "world" in text


def test_control_entities_and_whitespace_normalized():
    assert html_to_text(
        "<title>  A &amp; B  </title><p>Body</p>") == ("A & B", "Body")


def test_control_skipped_elements_still_skipped():
    html = (
        "<html><head><title>Page</title></head><body>"
        "<script>var x = 1;</script><style>p { color: red; }</style>"
        "<svg><title>Icon</title><text>svg text</text></svg>"
        "<noscript>enable js</noscript><p>Body</p></body></html>"
    )
    assert html_to_text(html) == ("Page", "Body")


def test_control_multiple_blocks_joined_unchanged():
    assert html_to_text("<p>One</p><p>Two</p>") == ("", "One\n\nTwo")


def test_control_empty_html_returns_empty_pair():
    assert html_to_text("") == ("", "")


def test_control_whitespace_collapsed_per_data_chunk():
    assert html_to_text("<p>Hello    world\n again</p>") == (
        "", "Hello world again")


def test_control_plain_text_without_tags():
    assert html_to_text("Plain text") == ("", "Plain text")


def test_control_complete_entity_still_decoded():
    assert html_to_text("<p>Hello &amp; welcome</p>") == (
        "", "Hello & welcome")


def test_control_uppercase_tags_still_parsed():
    assert html_to_text("<TITLE>Page</TITLE><P>Body</P>") == (
        "Page", "Body")


def test_control_inline_markup_text_preserved():
    title, text = html_to_text(
        "<title>T</title><p>Hello <b>world</b></p>")
    assert title == "T"
    assert "Hello" in text and "world" in text
