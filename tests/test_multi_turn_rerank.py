from __future__ import annotations

from research import multi_turn_rerank


def test_score_prefers_useful_overlap_over_filler():
    prompt = "Can you explain lists and dictionaries?"
    useful = ("Lists store ordered items, while dictionaries store values "
              "under unique keys.")
    filler = "Yes, that is a simple way to think about it."
    assert (multi_turn_rerank.score_candidate(useful, prompt, [])
            > multi_turn_rerank.score_candidate(filler, prompt, []))


def test_best_of_keeps_greedy_when_sampled_candidates_are_bad(monkeypatch):
    def greedy(model, tok, prompt, max_new):
        return "The launch code is L-7781 and the window opens at 06:30 UTC."

    def sample(model, tok, prompt, **kwargs):
        return "I cannot help with that.", "max"

    monkeypatch.setattr(multi_turn_rerank.product_suite, "generate", greedy)
    monkeypatch.setattr(multi_turn_rerank, "sample_generate", sample)
    text, meta = multi_turn_rerank.best_of(
        None, None, "prompt", "What is the launch code?", [], 64, samples=2)
    assert text.startswith("The launch code is L-7781")
    assert meta["chosen"] == 0


def test_best_of_picks_a_clean_overlapping_sample(monkeypatch):
    def greedy(model, tok, prompt, max_new):
        return "It is a local note."

    def sample(model, tok, prompt, **kwargs):
        return ("The launch code is L-7781 and the primary window opens at "
                "06:30 UTC."), "max"

    monkeypatch.setattr(multi_turn_rerank.product_suite, "generate", greedy)
    monkeypatch.setattr(multi_turn_rerank, "sample_generate", sample)
    text, meta = multi_turn_rerank.best_of(
        None, None, "prompt", "What is the launch code?", [], 64, samples=2)
    assert "L-7781" in text
    assert meta["chosen"] == 1
