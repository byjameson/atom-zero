"""Hidden tests for doc_ingest HTML inline-tag spacing.

Defect: _HTMLBlocks._flush joins buffered text data chunks with a space. Inline
elements such as <b>, <code>, <a> and <em> split one text run into multiple
chunks, so a space is inserted before punctuation: <p>The code is
<b>W-7781</b>.</p> became "The code is W-7781 .".
"""
from __future__ import annotations

from atomzero.doc_ingest import extract_bytes


def _texts(html: bytes) -> list[str]:
    return [block["text"] for block in extract_bytes("p.html", html)["blocks"]]


def test_inline_bold_does_not_insert_space_before_period():
    assert _texts(b"<p>The code is <b>W-7781</b>.</p>") == [
        "The code is W-7781."]


def test_inline_code_and_bold_punctuation():
    assert _texts(
        b"<p>Use <code>foo()</code>, then <b>bar</b>!</p>") == [
        "Use foo(), then bar!"]


def test_inline_link_and_emphasis_punctuation():
    assert _texts(
        b'<p>See <a href="x">the <em>manual</em></a>.</p>') == [
        "See the manual."]


def test_multiple_inline_tags_keep_original_spacing():
    assert _texts(b"<p>Hello <b>world</b>, <i>again</i>.</p>") == [
        "Hello world, again."]


def test_inline_strong_before_period():
    assert _texts(b"<p>Note: <strong>keep</strong>.</p>") == [
        "Note: keep."]


def test_inline_emphasis_before_question_mark():
    assert _texts(b"<p>Ready <em>now</em>?</p>") == ["Ready now?"]


def test_control_plain_paragraph_unchanged():
    assert _texts(b"<p>The code is W-7781.</p>") == ["The code is W-7781."]


def test_control_multiple_block_elements_stay_separate():
    extracted = extract_bytes("p.html", b"<p>First</p><p>Second</p>")
    assert [block["text"] for block in extracted["blocks"]] == [
        "First", "Second"]


def test_control_heading_and_sections_unchanged():
    extracted = extract_bytes(
        "p.html",
        b"<h1>Warranty</h1><p>The code is W-7781.</p>"
        b"<h2>Travel</h2><p>Book by Friday.</p>")
    assert [block["section"] for block in extracted["blocks"]] == [
        "Warranty", "Travel"]
    assert extracted["blocks"][1]["text"] == "Book by Friday."


def test_control_whitespace_is_collapsed_to_single_spaces():
    assert _texts(b"<p>Hello   \n  world</p>") == ["Hello world"]


def test_control_script_style_and_svg_are_skipped():
    extracted = extract_bytes(
        "p.html",
        b"<script>bad</script><style>x</style>"
        b"<svg><title>icon</title></svg><p>Body</p>")
    assert extracted["title"] == "p"
    assert [block["text"] for block in extracted["blocks"]] == ["Body"]


def test_control_title_is_extracted():
    extracted = extract_bytes(
        "p.html",
        b"<html><head><title>Policy</title></head>"
        b"<body><p>Body</p></body></html>")
    assert extracted["title"] == "Policy"


def test_control_heading_only_document_kept():
    extracted = extract_bytes("h.html", b"<h1>Only heading</h1>")
    assert [(block["text"], block["section"])
            for block in extracted["blocks"]] == [
        ("Only heading", "Only heading")]


def test_control_html_entities_are_decoded():
    assert _texts(b"<p>Tom &amp; Jerry</p>") == ["Tom & Jerry"]


def test_control_markdown_path_unchanged():
    extracted = extract_bytes("plain.md", b"Just body text, no heading.")
    assert [(block["text"], block["section"])
            for block in extracted["blocks"]] == [
        ("Just body text, no heading.", "")]
