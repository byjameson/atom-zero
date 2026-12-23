"""Hidden tests for add_teacher_note source_url authority validation.

Defect: ``add_teacher_note`` only checks the scheme and hostname.  Malformed
URLs with an invalid/out-of-range port or whitespace inside the authority are
accepted and stored instead of raising ``ValueError``.
"""
from __future__ import annotations

import pytest

from atomzero.teacher_notes import add_teacher_note


class _Docs:
    def __init__(self):
        self.notes = {}

    def add_text(self, source, text, title=None, meta=None):
        self.notes[source] = {
            "text": text, "title": title, "meta": meta}
        return 1


@pytest.mark.parametrize("url", [
    "http://example.com:bad",
    "https://example.com:abc/path",
])
def test_invalid_non_numeric_port_rejected(url):
    docs = _Docs()
    with pytest.raises(ValueError, match="source_url must be an http\\(s\\) URL"):
        add_teacher_note(docs, "t", "m", "topic", "answer", url)
    assert docs.notes == {}


@pytest.mark.parametrize("url", [
    "http://example.com:99999",
    "http://example.com:65536",
])
def test_out_of_range_port_rejected(url):
    docs = _Docs()
    with pytest.raises(ValueError, match="source_url must be an http\\(s\\) URL"):
        add_teacher_note(docs, "t", "m", "topic", "answer", url)
    assert docs.notes == {}


def test_negative_port_rejected():
    docs = _Docs()
    with pytest.raises(ValueError, match="source_url must be an http\\(s\\) URL"):
        add_teacher_note(
            docs, "t", "m", "topic", "answer",
            "http://example.com:-1")
    assert docs.notes == {}


@pytest.mark.parametrize("url", [
    "http://exa mple.com",
    "https://example .com/path",
])
def test_whitespace_in_authority_rejected(url):
    docs = _Docs()
    with pytest.raises(ValueError, match="source_url must be an http\\(s\\) URL"):
        add_teacher_note(docs, "t", "m", "topic", "answer", url)
    assert docs.notes == {}


def test_control_valid_http_urls_accepted():
    for url in (
            "http://example.com",
            "https://example.com:8443/a?b=1#c",
            "http://127.0.0.1:8080/x",
            "https://[::1]:8443/path"):
        docs = _Docs()
        note = add_teacher_note(docs, "t", "m", "topic", "answer", url)
        assert note["source_url"] == url
        assert len(docs.notes) == 1


def test_control_invalid_scheme_and_missing_host_still_rejected():
    for url in ("ftp://example.com/file", "http://", "https:///path"):
        docs = _Docs()
        with pytest.raises(ValueError, match="source_url must be an http\\(s\\) URL"):
            add_teacher_note(docs, "t", "m", "topic", "answer", url)
        assert docs.notes == {}


def test_control_valid_note_stored_unchanged():
    docs = _Docs()
    note = add_teacher_note(
        docs, "chatgpt", "gpt-4", "Topic", "answer body",
        "https://example.com/source")
    assert note["teacher"] == "chatgpt"
    assert note["model"] == "gpt-4"
    assert note["source_url"] == "https://example.com/source"
    assert note["title"] == "Teacher note: Topic"
    assert note["verified"] is False
    assert note["kind"] == "teacher"
    stored = docs.notes[note["source"]]
    assert stored["text"] == "Topic: Topic\n\nanswer body"
    assert stored["meta"]["verified"] is False


def test_control_empty_source_url_still_allowed():
    docs = _Docs()
    note = add_teacher_note(docs, "t", "m", "topic", "answer")
    assert note["source_url"] == ""
    assert len(docs.notes) == 1
