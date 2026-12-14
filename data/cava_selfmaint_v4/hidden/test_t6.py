import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.claims import shortest_claim


def test_three_sentences():
    text = ("First claim here is longer. Short claim! "
            "Middle claim is medium.")
    assert shortest_claim(text) == "Short claim!"


def test_tie_keeps_earlier():
    text = "Aaaa bbbb cccc. Dddd eeee ffff."
    assert shortest_claim(text) == "Aaaa bbbb cccc."


def test_empty_and_short():
    assert shortest_claim("") is None
    assert shortest_claim("Hi.") is None
