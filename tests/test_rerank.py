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
