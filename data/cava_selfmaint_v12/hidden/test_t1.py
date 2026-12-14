import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.doc_memory import DocMemory


def _legacy_doc():
    docs = DocMemory(":memory:")
    docs.add_text("a.txt", "alpha beta", title="A")
    docs.con.execute("DELETE FROM doc_meta")
    docs.con.commit()
    return docs


def test_legacy_doc_is_document():
    docs = _legacy_doc()
    try:
        hits = docs.search("alpha", kind="document")
        assert [hit["source"] for hit in hits] == ["a.txt"]
    finally:
        docs.close()


def test_legacy_doc_is_not_teacher():
    docs = _legacy_doc()
    try:
        assert docs.search("alpha", kind="teacher") == []
    finally:
        docs.close()


def test_normal_search_and_filters():
    docs = DocMemory(":memory:")
    try:
        docs.add_text("b.txt", "alpha gamma", title="B")
        docs.add_text("c.txt", "alpha delta", title="C")
        assert {hit["source"] for hit in docs.search("alpha")} == {
            "b.txt", "c.txt"}
        assert [hit["source"]
                for hit in docs.search("alpha", source="b.txt")] == ["b.txt"]
        assert [hit["source"] for hit in docs.search(
            "alpha", kind="document", source_prefix="b")] == ["b.txt"]
    finally:
        docs.close()
