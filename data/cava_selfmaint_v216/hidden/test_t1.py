"""Hidden tests for add_teacher_note non-string metadata validation."""
from __future__ import annotations

import pytest

from atomzero.teacher_notes import add_teacher_note


class _V214Docs:
    def __init__(self):
        self.notes = {}

    def add_text(self, source, text, title=None, meta=None):
        self.notes[source] = {
            "text": text, "title": title, "meta": meta}
        return 1


@pytest.mark.parametrize(("field", "bad"), [
    ("teacher", 123), ("teacher", True), ("teacher", ["x"]),
    ("model", 456), ("model", False),
    ("topic", 789), ("topic", ["t"]),
    ("source_url", []), ("source_url", False),
])
def test_metadata_fields_reject_non_string_values(field, bad):
    docs = _V214Docs()
    kwargs = {"teacher": "t", "model": "m", "topic": "top", "answer": "ans"}
    kwargs[field] = bad
    with pytest.raises(ValueError):
        add_teacher_note(docs, **kwargs)
    assert docs.notes == {}


def test_control_valid_metadata_is_stored():
    docs = _V214Docs()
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
    assert stored["meta"]["teacher"] == "chatgpt"


def test_control_none_and_empty_metadata_defaults_unchanged():
    docs = _V214Docs()
    note = add_teacher_note(docs, None, None, None, "answer")
    assert note["teacher"] == "manual"
    assert note["model"] == ""
    assert note["source_url"] == ""
    assert note["title"] == "Teacher note (manual)"
    empty = add_teacher_note(docs, "", "", "", "answer")
    assert empty["teacher"] == "manual"
    assert empty["title"] == "Teacher note (manual)"


def test_control_answer_type_rules_unchanged():
    docs = _V214Docs()
    note = add_teacher_note(docs, "t", "m", "topic", b"real bytes")
    assert "real bytes" in docs.notes[note["source"]]["text"]
    for bad in (["a", "b"], 42):
        with pytest.raises(ValueError):
            add_teacher_note(docs, "t", "m", "topic", bad)


def test_control_limits_controls_and_url_validation_unchanged():
    docs = _V214Docs()
    with pytest.raises(ValueError):
        add_teacher_note(docs, "chat\x7f", "m", "topic", "answer")
    with pytest.raises(ValueError):
        add_teacher_note(docs, "t", "m", "x" * 301, "answer")
    with pytest.raises(ValueError):
        add_teacher_note(docs, "t", "m", "topic", "answer",
                         "ftp://example.com/file")
    with pytest.raises(ValueError):
        add_teacher_note(docs, "t", "m", "topic", "")
