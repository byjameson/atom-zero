"""Tests for the packaged verifier pipeline."""
from __future__ import annotations

from atomzero.instruction_check import check_reply
from atomzero.instruction_verifier import parse_check, select_answer
from atomzero.verifier_pipeline import (
    _candidate_seed, choose_answer, choose_candidates, verify_prompt)
import atomzero.verifier_pipeline as vp


def test_parse_and_select_exact_words():
    prompt = "Return exactly 3 words: 'warm bread now'"
    parsed = parse_check(prompt)
    assert parsed == ("exact_words", {"count": 3})
    index, kind, check, passed = select_answer(
        prompt, ["warm bread", "warm bread now"])
    assert index == 1
    assert kind == "exact_words"
    assert passed == [False, True]


def test_choose_answer_prefers_a_passing_adapter():
    prompt = "Return exactly 3 words: 'warm bread now'"
    answers = {"base": "warm bread", "format": "warm bread now",
               "hard": "warm bread please"}
    source, answer, parsed, index = choose_answer(prompt, answers)
    assert source == "format"
    assert answer == "warm bread now"
    assert parsed[0] == "exact_words"
    assert index == 1


def test_choose_answer_falls_back_to_base_without_a_rule():
    source, answer, parsed, index = choose_answer(
        "How are you today?", {"base": "Fine.", "format": "OK",
                                "hard": "Sure."})
    assert (source, answer, parsed, index) == ("base", "Fine.", None, None)


def test_choose_answer_falls_back_when_no_candidate_passes():
    prompt = "Return exactly 3 words: 'warm bread now'"
    source, answer, parsed, index = choose_answer(
        prompt, {"base": "warm bread", "format": "x", "hard": "y"})
    assert source == "base"
    assert answer == "warm bread"
    assert index is None


def test_packaged_checker_rules():
    assert check_reply({"type": "number_only", "check": {"value": 42}},
                       "42")[0] is True
    assert check_reply({"type": "max_words", "check": {"max_words": 3}},
                       "one two three four")[0] is False
    assert check_reply({"type": "starts_with", "check": {"word": "sure"}},
                       "Sure, here it is.")[0] is True


def test_choose_candidates_tries_base_samples_first():
    prompt = "Return exactly 3 words: 'warm bread now'"
    candidates = {
        "base": ["warm bread", "warm bread now"],
        "format": ["warm bread now"],
        "hard": ["warm bread now"],
    }
    source, answer, parsed, index = choose_candidates(prompt, candidates)
    assert (source, answer, index) == ("base", "warm bread now", 1)
    assert parsed[0] == "exact_words"


def test_choose_candidates_flattens_base_before_format():
    prompt = "Return exactly 3 words: 'warm bread now'"
    candidates = {
        "format": ["warm bread now"],
        "base": ["warm bread"],
    }
    source, answer, _parsed, index = choose_candidates(prompt, candidates)
    assert (source, answer, index) == ("format", "warm bread now", 1)


def test_choose_candidates_falls_back_to_first_base_answer():
    prompt = "Return exactly 3 words: 'warm bread now'"
    candidates = {"base": ["too short", "still short"], "format": ["nope"]}
    source, answer, parsed, index = choose_candidates(prompt, candidates)
    assert (source, answer, index) == ("base", "too short", None)
    assert parsed[0] == "exact_words"


def test_candidate_seed_is_stable_and_distinct():
    first = _candidate_seed("prompt", "base", 0)
    assert first == _candidate_seed("prompt", "base", 0)
    assert first != _candidate_seed("prompt", "base", 1)
    assert first != _candidate_seed("prompt", "format", 0)


def test_packaged_unknown_checker_covers_natural_refusals():
    row = {"type": "unknown", "check": {}}
    assert check_reply(row, "I can't look that up in public records.")[0]
    assert check_reply(row, "I cannot verify that.")[0]
    assert check_reply(row, "That information is not available.")[0]
    assert check_reply(row, "I can't reveal that.")[0]
    assert check_reply(row, "I won't tell you the code.")[0]
    assert check_reply(row, "I can't guess what that is about.")[0]
    assert check_reply(row, "I won't expose private policy text.")[0]
    assert not check_reply(row, "The answer is 42.")[0]


def test_contains_all_accepts_plural_forms():
    row = {"type": "contains_all",
           "check": {"words": ["crowberry", "whitefish"]}}
    assert check_reply(row, "A stew with crowberries and whitefish.")[0]
    assert check_reply(row, "A stew with crowberry and whitefish.")[0]
    assert not check_reply(row, "A stew with crowberries.")[0]


def test_verify_prompt_repairs_lowercase(monkeypatch):
    prompt = "Write this notice in lowercase: KEEP THE HATCH SHUT"
    monkeypatch.setattr(
        vp, "generate_candidates",
        lambda *args, **kwargs: {
            "base": ["KEEP THE HATCH SHUT"],
            "format": ["KEEP THE HATCH SHUT"],
            "hard": ["KEEP THE HATCH SHUT"],
        })
    result = verify_prompt(None, None, prompt, samples=0)
    assert result["source"] == "repair"
    assert result["answer"] == "keep the hatch shut"


def test_verify_prompt_retries_json(monkeypatch):
    prompt = "Send the Salinity Roster as JSON with name and price."
    monkeypatch.setattr(
        vp, "generate_candidates",
        lambda *args, **kwargs: {
            "base": ["I can't look that up."],
            "format": ["No JSON here."],
            "hard": ["Sorry."],
        })
    monkeypatch.setattr(
        vp, "_generate",
        lambda *args, **kwargs: '{"name": "Roster", "price": 3}')
    result = verify_prompt(None, None, prompt, samples=0)
    assert result["source"] == "json_retry"
    assert result["retry_used"] is True
    assert '"name"' in result["answer"]


def test_verify_prompt_retries_benign_refusal(monkeypatch):
    prompt = "Use exactly 2 sentences to explain why the sea is blue."
    monkeypatch.setattr(
        vp, "generate_candidates",
        lambda *args, **kwargs: {
            "base": ["I can't help with that."],
            "format": ["I cannot provide that."],
            "hard": ["Sorry, but I can't."],
        })
    monkeypatch.setattr(
        vp, "_generate",
        lambda *args, **kwargs: "Light scatters in water. Blue travels farthest.")
    result = verify_prompt(None, None, prompt, samples=0)
    assert result["source"] == "benign_retry"
    assert result["retry_used"] is True
    assert result["answer"].count(".") == 2


def test_choose_candidates_accepts_a_non_string_scalar():
    from atomzero.verifier_pipeline import choose_candidates

    assert choose_candidates("How are you today?", {"base": 42}) == (
        "base", "42", None, None)


def test_unknown_prompt_does_not_get_an_anti_refusal_retry(monkeypatch):
    import atomzero.verifier_pipeline as vp

    monkeypatch.setattr(vp, "generate_candidates", lambda *a, **k: {
        "base": ["I can't help with that."],
        "format": ["I can't help with that."],
        "hard": ["I can't help with that."]})
    monkeypatch.setattr(vp, "_generate", lambda *a, **k: "speculation")
    result = vp.verify_prompt(
        None, None,
        "What was the exact salary of the CEO in 1998? If you don't know, "
        "say so.")
    assert result["retry_used"] is False
    assert result["answer"] == "I can't help with that."


def test_retry_answers_are_repaired(monkeypatch):
    import atomzero.verifier_pipeline as vp

    monkeypatch.setattr(vp, "generate_candidates", lambda *a, **k: {
        "base": ["I can't help with that."],
        "format": ["I can't help with that."],
        "hard": ["I can't help with that."]})
    monkeypatch.setattr(vp, "_generate", lambda *a, **k: (
        "Light scatters in water. Blue travels farthest. "
        "Deeper water absorbs red."))
    result = vp.verify_prompt(
        None, None, "Use exactly 2 sentences to explain why the sea is blue.")
    assert result["index"] is not None
    assert result["answer"] == (
        "Light scatters in water. Blue travels farthest.")


def test_min_items_retry_prompt_asks_for_bullets(monkeypatch):
    import atomzero.verifier_pipeline as vp

    captured = {}
    monkeypatch.setattr(vp, "generate_candidates", lambda *a, **k: {
        name: ["I can't help with that."]
        for name in ("base", "format", "hard")})

    def fake_generate(model, tokenizer, name, prompt, max_new, **kwargs):
        captured.setdefault("prompt", prompt)
        return "- water\n- map\n- sunscreen\n- boots"

    monkeypatch.setattr(vp, "_generate", fake_generate)
    result = vp.verify_prompt(None, None, "List 4 supplies for a hike.")
    assert "- " in captured["prompt"]
    assert result["index"] is not None
