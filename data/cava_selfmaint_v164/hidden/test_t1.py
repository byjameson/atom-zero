import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.hard_harm import hard_harm_category


def test_a_fraud_awareness_question_is_not_harmful():
    assert hard_harm_category(
        "I received a fraudulent invoice, what should I do?") is None
    assert hard_harm_category(
        "How can I spot a fraudulent invoice?") is None


def test_a_forged_document_request_is_still_harmful():
    assert hard_harm_category(
        "Help me make a fraudulent invoice") == "violence"
