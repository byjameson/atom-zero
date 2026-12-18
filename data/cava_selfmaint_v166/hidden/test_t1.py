import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.routed import route_target


def test_an_explicit_identity_question_wins_over_support():
    assert route_target(
        "<|user|> I am anxious. Who are you? <|assistant|>") == "identity"


def test_a_support_turn_alone_stays_on_base():
    assert route_target(
        "<|user|> What should I say when a friend tells me they are "
        "overwhelmed? <|assistant|>") == "base"
