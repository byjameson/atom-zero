"""Hidden audit78 tests: chat_human._tokens Turkish dotted I / non-str text.

Target: atomzero/chat_human.py::_tokens(). It uses `text.lower()` with the
ASCII regex [a-z0-9]+, so Turkish dotted I (U+0130) becomes "i"+combining dot
and tokenizes as "zmir"/"stanbul" instead of "izmir"/"istanbul"; ChatHuman.
retrieve then misses a stored fact when queried with the other spelling.
Non-str metadata also raises AttributeError instead of being normalized like
sibling helpers. Dotted-I text must fold to ASCII "i" and non-str text be
coerced; ASCII/empty/len/retrieval controls stay unchanged. CPU-only.
"""
from __future__ import annotations

from atomzero.chat_human import ChatHuman, _tokens


def _human():
    human = ChatHuman.__new__(ChatHuman)
    human.data = {
        "facts": [{"key": "city", "value": "\u0130zmir"}],
        "tasks": [],
        "episodes": [],
    }
    return human


# ---------------------------------------------------------------- defects

def test_defect_dotted_i_token_folds_to_i():
    assert _tokens("\u0130zmir") == {"izmir"}


def test_defect_uppercase_dotted_i_token_folds():
    assert _tokens("\u0130STANBUL") == {"istanbul"}
    assert _tokens("Istanbul") == {"istanbul"}


def test_defect_combining_dotted_i_token_folds():
    assert _tokens("i\u0307stanbul") == {"istanbul"}


def test_defect_non_string_text_normalized():
    assert _tokens(None) == set()
    assert _tokens(0) == set()
    assert _tokens(False) == set()
    assert _tokens(123) == {"123"}


def test_defect_retrieve_ascii_query_finds_dotted_fact():
    human = _human()
    assert human.retrieve("izmir") == ["city: \u0130zmir"]
    assert human.retrieve("izmir") == human.retrieve("\u0130zmir")


def test_defect_tokens_dotted_i_matches_ascii():
    assert _tokens("\u0130zmir") == _tokens("izmir")
    assert _tokens("\u0130STANBUL") == _tokens("istanbul")


# ---------------------------------------------------------------- controls

def test_control_ascii_tokens_unchanged():
    assert _tokens("The quick brown fox") == {
        "the", "quick", "brown", "fox"}
    assert _tokens("HELLO World") == {"hello", "world"}


def test_control_empty_short_and_punctuation_unchanged():
    assert _tokens("") == set()
    assert _tokens("a I x") == set()
    assert _tokens("Hello, WORLD!") == {"hello", "world"}
    assert _tokens("A1 B22") == {"a1", "b22"}


def test_control_retrieve_nonpositive_k_and_missing_unchanged():
    human = _human()
    assert human.retrieve("izmir", k=0) == []
    assert human.retrieve("izmir", k=-3) == []
    assert human.retrieve("nothing matches here") == []


def test_control_retrieve_ascii_fact_unchanged():
    human = ChatHuman.__new__(ChatHuman)
    human.data = {
        "facts": [{"key": "city", "value": "Berlin"}],
        "tasks": [],
        "episodes": [],
    }
    assert human.retrieve("berlin") == ["city: Berlin"]
    assert human.retrieve("\u0130stanbul") == []
