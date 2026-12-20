import hashlib

from atomzero.teacher_notes import add_teacher_note


class _Docs:
    def __init__(self):
        self.notes = {}

    def add_text(self, source, text, title=None, meta=None):
        self.notes[source] = {"text": text, "meta": meta}
        return 1


def test_the_source_names_the_provenance():
    docs = _Docs()
    first = add_teacher_note(docs, "chatgpt", "gpt-4", "t", "same answer",
                            "https://a.example")
    second = add_teacher_note(docs, "chatgpt", "claude", "t", "same answer",
                             "https://b.example")
    assert first["source"] != second["source"]
    assert len(docs.notes) == 2


def test_the_digest_describes_the_stored_text():
    docs = _Docs()
    note = add_teacher_note(docs, "t", "m", "topic", "line1\r\nline2")
    stored = docs.notes[note["source"]]["text"]
    assert note["sha256"] == hashlib.sha256(stored.encode()).hexdigest()
    assert note["bytes"] == len(stored.encode())


def test_a_long_teacher_label_still_distinguishes_sources():
    docs = _Docs()
    first = add_teacher_note(docs, "x" * 48 + "AAA", "m1", "t", "ans")
    second = add_teacher_note(docs, "x" * 48 + "BBB", "m2", "t", "ans")
    assert first["source"] != second["source"]


def test_control_characters_are_rejected_everywhere():
    import pytest

    from atomzero.teacher_notes import add_teacher_note

    docs = _Docs()
    for args in (("t", "m", "topic", "hello\x00world"),
                 ("chat\x7f", "m", "topic", "a"),
                 ("t", "m", "topic", "a", "http://example.com/\x00")):
        with pytest.raises(ValueError):
            add_teacher_note(docs, *args)
    add_teacher_note(docs, "t", "m", "topic", "line1\nline2")


def test_the_answer_must_be_text():
    import pytest

    from atomzero.teacher_notes import add_teacher_note

    docs = _Docs()
    add_teacher_note(docs, "t", "m", "topic", b"real bytes")
    assert any("real bytes" in note["text"] for note in docs.notes.values())
    for value in (["a", "b"], 42):
        with pytest.raises(ValueError):
            add_teacher_note(docs, "t", "m", "topic", value)


"""Hidden tests for add_teacher_note non-string metadata validation."""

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
