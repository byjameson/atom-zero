import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.doc_memory import hit_sources


def test_sources_unique_sorted():
    hits = [{"source": "b.pdf"}, {"source": "a.pdf"}, {"source": "b.pdf"},
            {"source": ""}, {}, {"source": None}, {"source": 3}]
    assert hit_sources(hits) == ["a.pdf", "b.pdf"]


def test_empty():
    assert hit_sources([]) == []
