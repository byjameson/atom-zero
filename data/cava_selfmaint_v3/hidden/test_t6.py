import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.claims import claim_sentences


def test_claim_sentences_order():
    text = "The sky is blue. Water is wet. The battery lasts 8 hours."
    assert claim_sentences(text) == [
        "The sky is blue.",
        "Water is wet.",
        "The battery lasts 8 hours.",
    ]


def test_claim_sentences_empty_and_short():
    assert claim_sentences("") == []
    assert claim_sentences("Hi.") == []
