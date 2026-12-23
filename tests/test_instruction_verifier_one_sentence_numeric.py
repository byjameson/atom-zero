"""Hidden audit66 tests: instruction_verifier one-sentence numeric form.

Target: atomzero/instruction_verifier.py::_parse_one_sentence(). It recognizes
only "one sentence"/"single sentence" word forms, so numeric prompts such as
"Answer in 1 sentence." or "Write 1-sentence summary." return None. Numeric
1 sentence/1-sentence forms must parse as one_sentence; existing word forms,
plural counts, two-plus counts and controls stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from atomzero.instruction_verifier import (
    _parse_one_sentence,
    parse_check,
    select_answer,
)


def _rule():
    return {"max_words": 35, "single_line": True}


# ---------------------------------------------------------------- defects

def test_defect_answer_in_one_sentence_numeric():
    assert parse_check("Answer in 1 sentence.") == ("one_sentence", _rule())


def test_defect_exactly_one_sentence_numeric():
    assert parse_check("Use exactly 1 sentence to explain.") == (
        "one_sentence", _rule())


def test_defect_hyphenated_one_sentence_numeric():
    assert parse_check("Write 1-sentence summary.") == (
        "one_sentence", _rule())


def test_defect_parse_one_sentence_lower_numeric_direct():
    assert _parse_one_sentence("answer in 1 sentence.") == _rule()


def test_defect_parse_one_sentence_extra_spaces():
    assert _parse_one_sentence("use 1   sentence here") == _rule()


def test_defect_select_answer_applies_numeric_one_sentence_rule():
    prompt = "Answer in 1 sentence."
    passed, kind, check, results = select_answer(
        prompt, ["First sentence. Second sentence.", "Only one sentence."])
    assert kind == "one_sentence"
    assert check == _rule()
    assert results[0] is False
    assert results[1] is True
    assert passed == 1


# ---------------------------------------------------------------- controls

def test_control_word_one_and_single_sentence_unchanged():
    assert parse_check("In one sentence, describe it.") == (
        "one_sentence", _rule())
    assert parse_check("Use single-sentence answer.") == (
        "one_sentence", _rule())


def test_control_two_sentences_unchanged():
    assert parse_check("Use exactly 2 sentences.") == (
        "sentence_count", {"count": 2})


def test_control_21_sentences_not_one_sentence():
    assert parse_check("Write 21 sentences.") == (
        "sentence_count", {"count": 21})


def test_control_plural_one_sentences_not_one_sentence():
    assert parse_check("Write 1 sentences.") is None


def test_control_empty_and_none_unchanged():
    assert _parse_one_sentence("") is None
    assert parse_check(None) is None
    assert parse_check("") is None


def test_control_unrelated_prompt_unchanged():
    assert parse_check("Say hello.") is None
