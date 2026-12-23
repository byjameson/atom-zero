"""Hidden audit64 tests: instruction_repair._sentence_count decimal/URL split.

Target: atomzero/instruction_repair.py::_sentence_count(). It splits on every
[.!?] run, unlike atomzero.instruction_check.sentences which only splits at
punctuation followed by whitespace/end. Decimals and URLs overcount sentences
and trigger spurious repairs. Boundary counting must match
instruction_check.sentences; existing truncation and controls stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from atomzero.instruction_check import sentences
from atomzero.instruction_repair import _sentence_count, repair_candidates


# ---------------------------------------------------------------- defects

def test_defect_decimal_sentence_count_matches_checker():
    text = "Pi is 3.14. It is useful."
    assert sentences(text) == 2
    assert _sentence_count(text) == 2


def test_defect_url_sentence_count_matches_checker():
    text = "Visit https://example.com. Then stop."
    assert sentences(text) == 2
    assert _sentence_count(text) == 2


def test_defect_version_number_sentence_count():
    text = "Version 2.5.1 is out. Next."
    assert _sentence_count(text) == 2


def test_defect_decimal_amount_sentence_count():
    text = "Use 1.5 kg. Then wait."
    assert _sentence_count(text) == 2


def test_defect_valid_decimal_candidate_not_repaired():
    candidates = [" Pi is 3.14. "]
    result = repair_candidates(
        "", ("sentence_count", {"count": 1}), candidates)
    assert result == candidates


def test_defect_valid_url_candidate_not_repaired():
    candidates = ["Visit https://example.com."]
    result = repair_candidates(
        "", ("sentence_count", {"count": 1}), candidates)
    assert result == candidates


def test_defect_repair_count_matches_checker_on_decimals():
    text = "Pi is 3.14. It is useful."
    assert _sentence_count(text) == sentences(text) == 2
    result = repair_candidates(
        "", ("sentence_count", {"count": 2}), [text])
    assert result == [text]


# ---------------------------------------------------------------- controls

def test_control_plain_sentences_counted():
    assert _sentence_count("One. Two.") == 2
    assert _sentence_count("Really? Yes! Maybe. No.") == 4


def test_control_empty_and_none_return_zero():
    assert _sentence_count("") == 0
    assert _sentence_count(None) == 0
    assert _sentence_count("   ") == 0


def test_control_standard_truncation_unchanged():
    prompt = "Use exactly 2 sentences to explain why we sneeze."
    candidates = ["Sneezes clear the nose. Dust triggers them. Colds too."]
    assert repair_candidates(
        prompt, ("sentence_count", {"count": 2}), candidates) == [
        candidates[0], "Sneezes clear the nose. Dust triggers them."]


def test_control_question_and_exclamation_truncation_unchanged():
    prompt = "Use exactly 2 sentences to explain why we sneeze."
    assert repair_candidates(
        prompt, ("sentence_count", {"count": 2}),
        ["Really? Yes! Maybe. No."]) == [
        "Really? Yes! Maybe. No.", "Really? Yes!"]


def test_control_closing_quote_truncation_unchanged():
    prompt = "Use exactly 2 sentences to explain why we sneeze."
    answer = 'He said "Stop." Then left. Again.'
    assert repair_candidates(
        prompt, ("sentence_count", {"count": 2}), [answer]) == [
        answer, 'He said "Stop." Then left.']
