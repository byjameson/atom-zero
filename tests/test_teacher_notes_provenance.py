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
