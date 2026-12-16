import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.doc_memory import DocMemory
from atomzero.knowledge_graph import entity_sources


def _docs(tmp_path, count):
    docs = DocMemory(tmp_path / "docs.db")
    for index in range(count):
        docs.add_text(
            f"doc{index}.txt", f"Ankara note {index}.",
            title=f"Doc {index}")
    return docs


def test_entity_sources_reports_total_matched_chunks_beyond_limit(tmp_path):
    docs = _docs(tmp_path, 5)
    try:
        data = entity_sources(docs, "Ankara", limit=2)
        assert data["entity"] == "Ankara"
        assert len(data["sources"]) == 2
        assert data["matched_chunks"] == 5
    finally:
        docs.close()


def test_entity_sources_small_match_and_empty_match_unchanged(tmp_path):
    docs = _docs(tmp_path, 2)
    try:
        data = entity_sources(docs, "Ankara", limit=10)
        assert data["matched_chunks"] == 2
        assert len(data["sources"]) == 2
        assert "Ankara" in data["sources"][0]["snippet"]
        assert data["method"] == "literal entity match + chunk co-occurrence"

        missing = entity_sources(docs, "Istanbul")
        assert missing["sources"] == []
        assert missing["matched_chunks"] == 0
        assert missing["connections"] == []
    finally:
        docs.close()
