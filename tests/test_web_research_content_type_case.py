"""Hidden tests for web_research.index_url Content-Type case handling.

Defect: index_url checks 'if "html" in ctype' case-sensitively. HTTP
Content-Type media types are case-insensitive, so a valid response such as
'Text/HTML; charset=UTF-8' or 'APPLICATION/XHTML+XML' is treated as plain
text, storing raw HTML markup and dropping the parsed title.
"""
from __future__ import annotations

import pytest

from atomzero import web_research
from atomzero.web_research import index_url


HTML = (
    "<html><head><title>Demo Page</title></head><body>"
    "<h1>Blue Lantern</h1>"
    "<p>The launch code is L-7781 and this note has enough text to index."
    "</p></body></html>"
)
URL = "https://example.org/page"


class _FakeDocs:
    def __init__(self, chunks: int = 3):
        self.calls = []
        self.chunks = chunks

    def add_text(self, source, text, title=""):
        self.calls.append({"source": source, "text": text, "title": title})
        return self.chunks


def _stub_fetch(monkeypatch, body, ctype):
    def fake_fetch(url, allow_private=False, timeout=15):
        return url, body, ctype
    monkeypatch.setattr(web_research, "fetch_url", fake_fetch)


def test_upper_case_text_html_content_type_is_parsed(monkeypatch):
    _stub_fetch(monkeypatch, HTML, "TEXT/HTML; charset=UTF-8")
    docs = _FakeDocs()
    page = index_url(docs, URL)
    assert page["title"] == "Demo Page"
    assert page["chunks"] == 3
    call = docs.calls[0]
    assert call["source"] == URL
    assert call["title"] == "Demo Page"
    assert "<p>" not in call["text"] and "<html>" not in call["text"]
    assert "launch code is L-7781" in call["text"]
    assert "<p>" not in page["preview"]


def test_mixed_case_text_html_content_type_is_parsed(monkeypatch):
    _stub_fetch(monkeypatch, HTML, "TeXt/HtMl; Charset=UTF-8")
    docs = _FakeDocs()
    page = index_url(docs, URL)
    assert page["title"] == "Demo Page"
    assert docs.calls[0]["title"] == "Demo Page"
    assert "<html>" not in docs.calls[0]["text"]
    assert "Blue Lantern" in docs.calls[0]["text"]


def test_upper_case_xhtml_content_type_is_parsed(monkeypatch):
    _stub_fetch(monkeypatch, HTML, "APPLICATION/XHTML+XML; charset=UTF-8")
    docs = _FakeDocs()
    page = index_url(docs, URL)
    assert page["title"] == "Demo Page"
    assert docs.calls[0]["title"] == "Demo Page"
    assert "launch code is L-7781" in docs.calls[0]["text"]
    assert "<p>" not in docs.calls[0]["text"]


def test_control_lowercase_html_still_parsed(monkeypatch):
    _stub_fetch(monkeypatch, HTML, "text/html; charset=utf-8")
    docs = _FakeDocs()
    page = index_url(docs, URL)
    assert page["title"] == "Demo Page"
    assert docs.calls[0]["title"] == "Demo Page"
    assert "launch code is L-7781" in docs.calls[0]["text"]


def test_control_plain_text_is_not_html_parsed(monkeypatch):
    body = "Plain text body long enough to index without markup."
    _stub_fetch(monkeypatch, body, "text/plain; charset=utf-8")
    docs = _FakeDocs()
    page = index_url(docs, URL)
    assert page["title"] == URL
    assert docs.calls[0]["title"] == URL
    assert docs.calls[0]["text"] == body
    assert page["preview"] == body[:400]


def test_control_explicit_title_wins_with_upper_case_html(monkeypatch):
    _stub_fetch(monkeypatch, HTML, "TEXT/HTML; charset=UTF-8")
    docs = _FakeDocs()
    page = index_url(docs, URL, title="Custom Title")
    assert page["title"] == "Custom Title"
    assert docs.calls[0]["title"] == "Custom Title"
    assert "launch code is L-7781" in docs.calls[0]["text"]
    assert "<html>" not in docs.calls[0]["text"]


def test_control_short_upper_case_html_is_rejected(monkeypatch):
    _stub_fetch(monkeypatch, "<html><body><p>hi</p></body></html>",
                "TEXT/HTML; charset=UTF-8")
    docs = _FakeDocs()
    with pytest.raises(ValueError, match="no usable text"):
        index_url(docs, URL)
    assert docs.calls == []


def test_control_short_lowercase_html_is_rejected(monkeypatch):
    _stub_fetch(monkeypatch, "<html><body><p>hi</p></body></html>",
                "text/html; charset=UTF-8")
    docs = _FakeDocs()
    with pytest.raises(ValueError, match="no usable text"):
        index_url(docs, URL)
    assert docs.calls == []
