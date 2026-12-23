"""Hidden audit62 tests 1/4: extractive_summary non-finite max_sentences.

Target: atomzero/doc_memory.py::extractive_summary(). `max_sentences` is
coerced with int(max_sentences) inside except (TypeError, ValueError), so a
non-finite float such as inf/-inf raises OverflowError instead of falling
back to the documented default max_sentences=5 used for other invalid values.
Non-finite values must fall back to 5 (clamped 1..20) like TypeError/ValueError;
valid ints/coercions, deduplication, truncation and empty-chunk behavior stay
unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import pytest

from atomzero.doc_memory import extractive_summary


CHUNKS = [
    "Alpha beta gamma delta. One two three four. Five six seven eight.",
    "Nine ten eleven twelve. Thirteen fourteen fifteen. Sixteen seventeen.",
    "Eighteen nineteen twenty. Twenty one twenty two. Twenty three twenty four.",
    "Twenty five twenty six. Twenty seven twenty eight. Twenty nine thirty.",
]


def _default_result():
    return extractive_summary(CHUNKS, max_sentences=5)


# ---------------------------------------------------------------- defects

def test_defect_positive_inf_falls_back_to_default():
    result = extractive_summary(CHUNKS, max_sentences=float("inf"))
    assert result == _default_result()
    assert len(result["sentences"]) <= 5


def test_defect_negative_inf_falls_back_to_default():
    result = extractive_summary(CHUNKS, max_sentences=float("-inf"))
    assert result == _default_result()


def test_defect_inf_with_short_single_sentence():
    result = extractive_summary(["Only one sentence."],
                                max_sentences=float("inf"))
    assert result["sentences"] == ["Only one sentence."]
    assert result["method"] == "extractive"


def test_defect_inf_with_empty_chunks_returns_empty_result():
    result = extractive_summary([], max_sentences=float("inf"))
    assert result == {"text": "", "sentences": [], "method": "extractive",
                      "candidates": 0}


def test_defect_inf_matches_invalid_string_fallback():
    from_inf = extractive_summary(CHUNKS, max_sentences=float("inf"))
    from_bad = extractive_summary(CHUNKS, max_sentences="not-an-int")
    assert from_inf == from_bad


# ---------------------------------------------------------------- controls

def test_control_default_and_explicit_five_match():
    assert extractive_summary(CHUNKS) == _default_result()


def test_control_explicit_valid_limit_preserved():
    result = extractive_summary(CHUNKS, max_sentences=2)
    assert len(result["sentences"]) <= 2
    assert result["method"] == "extractive"


def test_control_numeric_string_and_float_coercion_preserved():
    assert (extractive_summary(CHUNKS, max_sentences="2")
            == extractive_summary(CHUNKS, max_sentences=2))
    assert (extractive_summary(CHUNKS, max_sentences=2.9)
            == extractive_summary(CHUNKS, max_sentences=2))


def test_control_nan_bool_none_invalid_values_fallback():
    nan_result = extractive_summary(CHUNKS, max_sentences=float("nan"))
    assert nan_result == _default_result()
    assert extractive_summary(CHUNKS, max_sentences=None) == _default_result()


def test_control_clamping_negative_zero_and_huge_unchanged():
    zero = extractive_summary(CHUNKS, max_sentences=0)
    assert len(zero["sentences"]) == 1
    neg = extractive_summary(CHUNKS, max_sentences=-4)
    assert len(neg["sentences"]) == 1
    huge = extractive_summary(CHUNKS, max_sentences=10 ** 6)
    assert huge == extractive_summary(CHUNKS, max_sentences=20)


def test_control_max_chars_and_dedup_unchanged():
    chunks = ["Same line here. Same line here. Other line here."]
    result = extractive_summary(chunks, max_sentences=5, max_chars=18)
    assert len(result["text"]) <= 18
    assert result["sentences"] == ["Same line here.", "Other line here."]
