import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.expert_router import route_text


def test_classic_arithmetic_routes_to_math():
    assert route_text("What is the sum of 2 and 3?")["expert"] == "math"


def test_a_document_question_still_uses_the_document_expert():
    assert route_text("What is the refund policy?")["expert"] == "document"
