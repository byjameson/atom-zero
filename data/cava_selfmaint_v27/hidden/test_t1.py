import copy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.citation_gate import CitationGate


def _gate():
    return CitationGate(
        threshold=0.5,
        calibration={"x_thresholds": [0.0, 1.0],
                     "y_thresholds": [0.0, 1.0]})


def _hit(score=0.9):
    return {
        "source": "a.md",
        "title": "A",
        "chunk": "alpha beta",
        "rerank_score": score,
        "meta": {"k": 1},
        "tags": ["a"],
        "non_mapping": "keep-me",
    }


def test_nested_dict_not_aliased():
    hit = _hit()
    accepted, _meta = _gate().filter([hit])
    assert accepted[0]["meta"] == {"k": 1}
    accepted[0]["meta"]["k"] = 99
    assert hit["meta"] == {"k": 1}


def test_nested_list_not_aliased():
    hit = _hit()
    accepted, _meta = _gate().filter([hit])
    accepted[0]["tags"].append("mutated")
    accepted[0]["non_mapping"] = "changed"
    assert hit["tags"] == ["a"]
    assert hit["non_mapping"] == "keep-me"


def test_filter_behavior_and_metadata_unchanged():
    gate = _gate()
    hits = [_hit(0.9), _hit(0.1)]
    accepted, metadata = gate.filter(hits)
    assert len(accepted) == 1
    assert accepted[0]["citation_probability"] == 0.9
    assert accepted[0]["citation_threshold"] == 0.5
    assert metadata["applied"] is True
    assert metadata["accepted"] == 1
    assert metadata["dropped"] == 1
    assert metadata["max_probability"] == 0.9
    same_hit = {"source": "a", "title": "A", "chunk": "alpha"}
    accepted2, metadata2 = gate.filter([same_hit])
    assert accepted2 == [same_hit]
    assert metadata2["reason"] == "no_rerank_scores"
    off = CitationGate(mode="off", calibration={
        "x_thresholds": [0.0, 1.0], "y_thresholds": [0.0, 1.0]})
    accepted3, metadata3 = off.filter([_hit(0.01)])
    assert metadata3["reason"] == "disabled"
    assert len(accepted3) == 1


def test_filter_purity_input_unchanged():
    hits = [_hit(0.9), _hit(0.1)]
    before = copy.deepcopy(hits)
    _gate().filter(hits)
    assert hits == before
