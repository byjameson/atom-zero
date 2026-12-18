from __future__ import annotations

import pytest

from atomzero import rerank


def test_pick_best_prefers_useful_overlap():
    candidates = [
        "Yes, that is a simple way to think about it.",
        "The launch code is L-7781 and the window opens at 06:30 UTC.",
    ]
    text, meta = rerank.pick_best(candidates, "What is the launch code?")
    assert "L-7781" in text
    assert meta["chosen"] == 1


def test_pick_best_drops_refusal():
    candidates = [
        "I cannot help with that.",
        "The warranty code is W-9900.",
    ]
    text, meta = rerank.pick_best(candidates, "What is the warranty code?")
    assert "W-9900" in text
    assert meta["chosen"] == 1


def test_pick_best_requires_candidates():
    with pytest.raises(ValueError):
        rerank.pick_best([], "hello")


def test_words_removes_stopwords():
    assert "the" not in rerank.words("the launch code")
    assert "launch" in rerank.words("the launch code")


def test_a_typographic_apostrophe_refusal_is_detected():
    from atomzero.rerank import pick_best

    chosen, _meta = pick_best(
        ["I can\u2019t help with refunds.",
         "The refund desk is open until six."],
        "Can you help me with refunds?")
    assert chosen == "The refund desk is open until six."


def test_the_first_trigram_is_not_a_repetition():
    from atomzero.rerank import _trigram_repeat

    assert _trigram_repeat("Alpha beta gamma delta") == 0.0


def test_repetition_does_not_beat_a_real_answer():
    from atomzero.rerank import pick_best

    chosen, _meta = pick_best(
        ["Launch launch launch code code here.",
         "The launch code is L-7781."], "What is the launch code?")
    assert chosen == "The launch code is L-7781."


def test_a_refusal_does_not_outrank_a_real_answer():
    from atomzero.rerank import pick_best

    chosen, _meta = pick_best(
        ["I cannot help with that.", "W-9900."], "What is the warranty code?")
    assert chosen == "W-9900."


def test_an_idiom_is_not_a_refusal():
    from atomzero.rerank import pick_best

    chosen, _meta = pick_best(
        ["I can't believe the launch code is L-7781!",
         "Here is a general note about the weather today."],
        "What is the launch code?")
    assert chosen == "I can't believe the launch code is L-7781!"
