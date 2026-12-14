import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.doc_memory import source_pages


def test_pages_unique_sorted():
    hits = [{"page": 3}, {"page": 1}, {"page": 3}, {"page": None},
            {"page": "5"}, {}, {"page": True}]
    assert source_pages(hits) == [1, 3]


def test_pages_empty():
    assert source_pages([]) == []
