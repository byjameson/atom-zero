import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.doc_memory import hit_titles


def test_titles_unique_sorted():
    hits = [{"title": "B"}, {"title": "A"}, {"title": "B"}, {"title": ""},
            {}, {"title": None}, {"title": 3}]
    assert hit_titles(hits) == ["A", "B"]


def test_empty():
    assert hit_titles([]) == []
