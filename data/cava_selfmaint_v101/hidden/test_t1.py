import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.doc_memory import add_citation_source, grounded_answer


def test_later_hit_refreshes_source_provenance():
    sources = {}
    add_citation_source(
        sources,
        {"source": "note.txt", "title": "Note", "page": 1})
    add_citation_source(
        sources,
        {"source": "note.txt", "page": 2, "verified": True,
         "reviewer": "alice", "verified_at": "2026-01-01T00:00:00",
         "source_url": "https://example.test/note", "kind": "teacher"})
    row = sources["note.txt"]
    assert row["pages"] == [1, 2]
    assert row["verified"] is True
    assert row["reviewer"] == "alice"
    assert row["verified_at"] == "2026-01-01T00:00:00"
    assert row["source_url"] == "https://example.test/note"
    assert row["kind"] == "teacher"


def test_grounded_answer_source_row_keeps_verified_metadata():
    hits = [
        {"source": "note.txt", "title": "Note", "page": 3,
         "chunk": "The launch code is L-7781.", "rerank_score": 0.9},
        {"source": "note.txt", "title": "Note", "page": 4,
         "chunk": "The launch code is L-7781 again.",
         "rerank_score": 0.9,
         "verified": True, "reviewer": "alice",
         "verified_at": "2026-01-01T00:00:00",
         "source_url": "https://example.test/note"},
    ]
    answer = grounded_answer("What is the launch code?", hits)
    assert answer["refused"] is False
    assert len(answer["sources"]) == 1
    row = answer["sources"][0]
    assert row["pages"] == [3, 4]
    assert row["verified"] is True
    assert row["reviewer"] == "alice"
    assert row["source_url"] == "https://example.test/note"


def test_first_hit_title_and_provenance_are_not_erased():
    sources = {}
    add_citation_source(
        sources,
        {"source": "s.txt", "title": "First", "page": 1,
         "section": "Intro", "kind": "document", "verified": False,
         "reviewer": "bob", "source_url": "u1"})
    add_citation_source(
        sources,
        {"source": "s.txt", "title": "Second", "page": 1,
         "section": "Intro", "chunk": "plain chunk"})
    row = sources["s.txt"]
    assert row["title"] == "First"
    assert row["verified"] is False
    assert row["reviewer"] == "bob"
    assert row["source_url"] == "u1"
    assert row["pages"] == [1]
    assert row["sections"] == ["Intro"]
