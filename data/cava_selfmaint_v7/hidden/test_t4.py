import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.claims import claim_count


def test_three_claims():
    text = ("First claim here is longer. Short claim! "
            "Middle claim is medium.")
    assert claim_count(text) == 3


def test_empty_and_short():
    assert claim_count("") == 0
    assert claim_count("Hi.") == 0
