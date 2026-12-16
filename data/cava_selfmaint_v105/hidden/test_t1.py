import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.format_router import route_format


def test_longer_word_sharing_the_opener_prefix_is_not_an_opener():
    out = route_format("Start your reply with 'Sure' and name a boat.",
                       "Surely the answer is a heron.")
    assert out == "Sure \u2014 surely the answer is a heron."


def test_short_word_sharing_the_opener_prefix_is_not_an_opener():
    out = route_format("Begin with 'No' and answer the question.",
                       "Nobody knows the answer.")
    assert out == "No \u2014 nobody knows the answer."


def test_exact_and_punctuated_openers_are_still_not_duplicated():
    reply = "Sure \u2014 how about Heron?"
    assert route_format("Begin with 'Sure' and name a boat.", reply) == reply
    assert route_format("Start with 'Sure'. Name a boat.",
                        "Sure, how about Heron?") == "Sure, how about Heron?"
