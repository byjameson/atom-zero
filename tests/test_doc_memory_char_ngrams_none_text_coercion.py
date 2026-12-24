"""Hidden audit74 tests: doc_memory._char_ngrams None/falsy text coercion.

Target: atomzero/doc_memory.py::_char_ngrams(). It calls str(text).lower()
without the `or ""` used by sibling text helpers, so None/falsy values become
literal "none"/"false"/"0" and produce non-zero embeddings; embed_text(None)
differs from embed_text("") and similarity(None, None) is 1.0. Falsy/None
text must fold to empty (zero vector, zero similarity) while valid text,
truthy numeric coercion, punctuation/whitespace and custom dims stay
unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import pytest

from atomzero.doc_memory import (_char_ngrams, embed_text,
                                 embedding_similarity)


# ---------------------------------------------------------------- defects

def test_defect_char_ngrams_none_is_empty():
    assert _char_ngrams(None) == []


def test_defect_embed_text_none_equals_empty_zero_vector():
    vector = embed_text(None)
    assert vector == embed_text("")
    assert vector == [0.0] * 512
    assert sum(vector) == 0.0


def test_defect_similarity_none_none_is_zero():
    assert embedding_similarity(None, None) == 0.0


def test_defect_similarity_none_and_text_is_zero():
    assert embedding_similarity(None, "none of this") == 0.0
    assert embedding_similarity("none of this", None) == 0.0


def test_defect_falsy_zero_false_fold_to_empty():
    assert _char_ngrams(0) == []
    assert _char_ngrams(False) == []
    assert embed_text(0) == embed_text("")
    assert embed_text(False) == embed_text("")


# ---------------------------------------------------------------- controls

def test_control_valid_hello_ngrams_and_unit_embedding_unchanged():
    assert _char_ngrams("hello") == [
        " he", "hel", "ell", "llo", "lo ",
        " hel", "hell", "ello", "llo ",
        " hell", "hello", "ello "]
    assert _char_ngrams("hello") == _char_ngrams("HELLO")
    vector = embed_text("hello")
    assert len(vector) == 512
    assert sum(value * value for value in vector) == pytest.approx(1.0)


def test_control_valid_similarity_unchanged():
    assert embedding_similarity("hello world", "hello world") == pytest.approx(
        1.0)
    assert embedding_similarity("", "") == 0.0
    assert embedding_similarity("", "hello") == 0.0
    assert 0.0 <= embedding_similarity("alpha", "beta") <= 1.0


def test_control_truthy_nonstring_still_stringified():
    assert _char_ngrams(123) == _char_ngrams("123")
    assert embed_text(123) == embed_text("123")
    assert len(_char_ngrams(123)) > 0


def test_control_whitespace_and_punctuation_only_still_empty():
    for text in ("", "   ", "!!!", "\n\t"):
        assert _char_ngrams(text) == []
        assert embed_text(text) == [0.0] * 512


def test_control_custom_dim_unchanged():
    assert len(embed_text(None, dim=8)) == 8
    assert embed_text(None, dim=8) == [0.0] * 8
    vector = embed_text("hello", dim=8)
    assert len(vector) == 8
    assert sum(value * value for value in vector) == pytest.approx(1.0)
