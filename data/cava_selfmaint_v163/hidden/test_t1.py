import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.rerank import pick_best


def test_an_idiom_is_not_a_refusal():
    chosen, _meta = pick_best(
        ["I can't believe the launch code is L-7781!",
         "Here is a general note about the weather today."],
        "What is the launch code?")
    assert chosen == "I can't believe the launch code is L-7781!"


def test_a_real_refusal_is_still_detected():
    chosen, _meta = pick_best(
        ["I can't help with that.", "W-9900."], "What is the warranty code?")
    assert chosen == "W-9900."
