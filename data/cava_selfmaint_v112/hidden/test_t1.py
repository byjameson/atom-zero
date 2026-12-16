import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.doc_memory import DocMemory
from atomzero.relations import extract_relations, relation_path


def _many_relation_docs(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    sentences = [f"Node{i} was born in Place{i}." for i in range(500)]
    sentences.append("Zeta is the capital of Yotta.")
    docs.add_text("many.txt", "\n\n".join(sentences), title="Many relations")
    return docs


def test_relation_path_uses_edges_after_first_500(tmp_path):
    docs = _many_relation_docs(tmp_path)
    try:
        result = relation_path(docs, "Zeta", "Yotta", max_depth=1)
        assert result["found"] is True
        assert result["hops"] == 1
        assert result["path"] == ["Zeta", "Yotta"]
        assert result["edges"][0]["relation"] == "capital_of"
    finally:
        docs.close()


def test_extract_relations_limits_and_filters_unchanged(tmp_path):
    docs = _many_relation_docs(tmp_path)
    try:
        all_rows = extract_relations(docs, limit=5000)
        assert all_rows["limit"] == 5000
        assert all_rows["count"] == 501
        assert len(all_rows["relations"]) == 501
        assert all_rows["weights_changed"] is False

        default = extract_relations(docs)
        assert default["limit"] == 100
        assert default["count"] == 501
        assert len(default["relations"]) == 100

        small = extract_relations(docs, limit=3)
        assert small["limit"] == 3
        assert len(small["relations"]) == 3

        capitals = extract_relations(docs, relation="capital_of")
        assert capitals["count"] == 1
        assert capitals["relations"][0]["subject"] == "Zeta"
        assert capitals["relations"][0]["object"] == "Yotta"

        fallback = extract_relations(docs, limit="not-a-number")
        assert fallback["limit"] == 100
    finally:
        docs.close()
