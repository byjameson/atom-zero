import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.doc_memory import grounded_answer, retrieval_confidence


def test_empty_hits_refused():
    result = grounded_answer("alpha", [])
    assert result["refused"] is True
    assert result["reason"] == "no_hits"
    assert result["sources"] == []
    assert result["evidence"] == []
    assert result["confidence"] == retrieval_confidence("alpha", [])
    assert result["text"].strip()
    assert result["gate"] == {}


def test_empty_hits_with_budget():
    result = grounded_answer("alpha", [], max_context_chars=500)
    assert result["refused"] is True
    assert result["reason"] == "no_hits"
    assert result["sources"] == []
    assert result["evidence"] == []
