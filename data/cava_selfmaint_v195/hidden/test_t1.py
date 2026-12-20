from __future__ import annotations

from atomzero.doc_memory import DocMemory


def _crowded(kind_repeat: int = 8) -> DocMemory:
    mem = DocMemory(":memory:")
    for index in range(40):
        mem.add_text(
            f"t{index:02d}.txt",
            ("unique zebra kira shared evidence " * kind_repeat)
            + f" teacher{index}",
            meta={"kind": "teacher"},
        )
    mem.add_text(
        "d.txt", "unique zebra kira shared evidence",
        meta={"kind": "document"},
    )
    return mem


def test_document_kind_filter_is_applied_before_the_candidate_limit():
    mem = _crowded()
    try:
        hits = mem.search("zebra", kind="document", rerank=False)
        assert [hit["source"] for hit in hits] == ["d.txt"]
        assert all(hit["kind"] == "document" for hit in hits)
    finally:
        mem.close()


def test_document_kind_filter_with_rerank_still_finds_the_document():
    mem = _crowded()
    try:
        hits = mem.search("zebra", kind="document")
        assert [hit["source"] for hit in hits] == ["d.txt"]
        assert all(hit["kind"] == "document" for hit in hits)
    finally:
        mem.close()


def test_control_teacher_kind_filter_remains_scoped():
    mem = _crowded()
    try:
        hits = mem.search("zebra", kind="teacher", rerank=False)
        assert hits
        assert all(hit["kind"] == "teacher" for hit in hits)
        assert all(hit["source"] != "d.txt" for hit in hits)
    finally:
        mem.close()


def test_control_legacy_document_without_meta_is_still_a_document():
    mem = DocMemory(":memory:")
    try:
        mem.add_text("a.txt", "alpha beta")
        mem.con.execute("DELETE FROM doc_meta")
        mem.con.commit()
        hits = mem.search("alpha", kind="document")
        assert [hit["source"] for hit in hits] == ["a.txt"]
        assert mem.search("alpha", kind="teacher") == []
    finally:
        mem.close()


def test_control_plain_document_kind_search_still_returns_the_document():
    mem = DocMemory(":memory:")
    try:
        mem.add_text("a.txt", "alpha beta")
        hits = mem.search("alpha", kind="document")
        assert [hit["source"] for hit in hits] == ["a.txt"]
    finally:
        mem.close()
