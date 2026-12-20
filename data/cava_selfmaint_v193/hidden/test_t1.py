from __future__ import annotations

from atomzero.doc_ingest import extract_bytes


def test_markdown_heading_only_keeps_heading_text_and_section():
    extracted = extract_bytes("heading.md", b"# Only heading")
    assert extracted["format"] == "md"
    assert extracted["title"] == "heading"
    assert [(block["text"], block["section"]) for block in extracted["blocks"]] == [
        ("Only heading", "Only heading")
    ]


def test_markdown_multiple_headings_only_keeps_the_final_heading():
    extracted = extract_bytes(
        "headings.md", b"# First heading\n\n## Second heading")
    assert [(block["text"], block["section"]) for block in extracted["blocks"]] == [
        ("Second heading", "Second heading")
    ]


def test_control_markdown_heading_with_body_is_not_returned_as_raw_markup():
    extracted = extract_bytes(
        "body.md", b"# Warranty\n\nThe code is W-7781.")
    assert [(block["text"], block["section"]) for block in extracted["blocks"]] == [
        ("The code is W-7781.", "Warranty")
    ]


def test_control_html_heading_only_and_plain_markdown_still_work():
    html = extract_bytes("h.html", b"<h1>Only heading</h1>")
    assert [(block["text"], block["section"]) for block in html["blocks"]] == [
        ("Only heading", "Only heading")
    ]
    plain = extract_bytes("plain.md", b"Just body text, no heading.")
    assert [(block["text"], block["section"]) for block in plain["blocks"]] == [
        ("Just body text, no heading.", "")
    ]
