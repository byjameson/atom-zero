import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.citation_gate import CitationGate

CALIBRATION = {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0, 1.0]}


def test_filter_keeps_non_json_metadata():
    gate = CitationGate(calibration=CALIBRATION)
    accepted, metadata = gate.filter(
        [{"rerank_score": 0.9, "where": Path("a"), "tags": ("a",), 1: "k"}])
    assert metadata["applied"] is True
    assert accepted[0]["where"] == Path("a")
    assert accepted[0]["tags"] == ("a",)
    assert accepted[0][1] == "k"


def test_filter_still_copies_scored_hits():
    gate = CitationGate(calibration=CALIBRATION)
    hit = {"rerank_score": 0.9, "nested": {"a": 1}}
    accepted, _ = gate.filter([hit])
    accepted[0]["nested"]["a"] = 2
    assert hit["nested"]["a"] == 1
