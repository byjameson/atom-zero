import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.expert_router import route_text


def test_an_imperative_code_request_is_routed_to_code():
    assert route_text("Fix the test which fails on Windows")["expert"] == "code"


def test_a_document_question_still_uses_the_document_expert():
    assert route_text("What is the refund policy?")["expert"] == "document"
