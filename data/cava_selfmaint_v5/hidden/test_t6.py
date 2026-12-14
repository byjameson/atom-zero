import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.claims import claim_spans


def test_spans_match_source():
    text = ("First claim here is longer. Short claim! "
            "Middle claim is medium.")
    spans = claim_spans(text)
    assert spans == [[0, 27], [28, 40], [41, 64]]
    assert [text[start:end] for start, end in spans] == [
        "First claim here is longer.", "Short claim!",
        "Middle claim is medium."]


def test_spans_empty():
    assert claim_spans("") == []
    assert claim_spans("Hi.") == []
