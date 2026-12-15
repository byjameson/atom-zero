import copy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.doc_memory import rerank_hits


def _hits():
    return [
        {"chunk": "alpha beta", "source": "a", "title": "A", "score": 1.0},
        {"chunk": "gamma delta", "source": "b", "title": "B", "score": 2.0},
        {"chunk": "epsilon zeta", "source": "c", "title": "C", "score": 3.0},
    ]


def test_no_terms_returns_copied_hits():
    hits = _hits()
    result = rerank_hits("the of", hits, k=2)
    assert result == hits[:2]
    result[0]["title"] = "MUTATED"
    assert hits[0]["title"] == "A"


def test_no_terms_limit_and_empty_unchanged():
    hits = _hits()
    assert rerank_hits("the of", hits, k=0) == []
    assert rerank_hits("the of", [], k=3) == []
    assert len(rerank_hits("the of", hits, k=10)) == 3


def test_scored_path_unchanged():
    hits = _hits()
    before = copy.deepcopy(hits)
    first = rerank_hits("alpha beta", hits, k=2)
    second = rerank_hits("alpha beta", hits, k=2)
    assert first == second
    assert hits == before
    assert first[0]["source"] == "a"
    assert "rerank_score" in first[0]


def test_non_mapping_fields_preserved_and_not_aliased():
    hits = [{"chunk": "alpha beta", "source": "a", "title": "A",
             "score": 1.0, "meta": "not-a-mapping", "tags": ["x"]}]
    result = rerank_hits("the of", hits, k=1)
    assert result[0]["meta"] == "not-a-mapping"
    assert result[0]["tags"] == ["x"]
    result[0]["meta"] = "changed"
    assert hits[0]["meta"] == "not-a-mapping"
