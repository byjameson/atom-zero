import copy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.claims import link_evidence


def _claim():
    return {
        "text": "alpha beta",
        "terms": ["alpha"],
        "numbers": ["1"],
        "entities": ["Alpha"],
        "codes": ["AB-1"],
    }


def test_nested_claim_lists_are_not_aliased():
    claim = _claim()
    result = link_evidence([claim], [], min_coverage=0.45)
    assert result[0]["terms"] == ["alpha"]
    result[0]["terms"].append("mutated")
    assert claim["terms"] == ["alpha"]


def test_other_nested_lists_not_aliased():
    claim = _claim()
    result = link_evidence([claim], [], min_coverage=0.45)
    result[0]["numbers"].append("2")
    result[0]["entities"].append("Beta")
    result[0]["codes"].append("XY-2")
    assert claim["numbers"] == ["1"]
    assert claim["entities"] == ["Alpha"]
    assert claim["codes"] == ["AB-1"]


def test_normal_linking_unchanged():
    claim = _claim()
    before = copy.deepcopy(claim)
    hits = [{"chunk": "alpha beta is supported", "source": "a.md",
             "title": "A"}]
    result = link_evidence([claim], hits, min_coverage=0.45)
    assert result[0]["status"] in ("supported", "weak")
    assert result[0]["evidence"]["source"] == "a.md"
    assert result[0]["claim_id"].startswith("c")
    assert claim == before


def test_empty_and_non_mapping_claims_unchanged():
    assert link_evidence([], []) == []
    non_mapping = link_evidence(["alpha beta"], [], min_coverage=0.45)
    assert non_mapping == [{
        "text": "alpha beta",
        "claim_id": non_mapping[0]["claim_id"],
        "support": 0.0,
        "status": "unsupported",
        "evidence": None,
    }]
