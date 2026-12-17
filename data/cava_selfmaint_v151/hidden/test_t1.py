import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.knowledge_graph import build_graph, entity_sources


class _Docs:
    def __init__(self, chunks):
        self._chunks = chunks

    def chunks(self, limit=500):
        return self._chunks[:limit]


def _corpus():
    chunks = [{"chunk": f"Turkey is Hub{i}", "source": f"s{i}"}
              for i in range(1000)]
    chunks.append({"chunk": "Ankara is Turkey", "source": "late"})
    return _Docs(chunks)


def test_connections_use_the_same_window_as_sources():
    result = entity_sources(_corpus(), "Ankara")
    assert result["matched_chunks"] == 1
    assert result["connections"]
    assert any("ankara" in (edge["source"].lower(),
                            edge["target"].lower())
               for edge in result["connections"])


def test_the_graph_sees_the_late_chunk():
    graph = build_graph(_corpus(), limit_chunks=5000, max_entities=200)
    assert any("ankara" in (edge["source"].lower(),
                            edge["target"].lower())
               for edge in graph["edges"])
