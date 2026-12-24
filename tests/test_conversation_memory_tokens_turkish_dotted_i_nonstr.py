"""Hidden audit82 tests: conversation_memory._tokens Turkish dotted I / non-str.

Target: atomzero/conversation_memory.py::_tokens. Plain .lower() leaves a
combining dot after capital dotted İ, so "İstanbul" tokenizes as ["i",
"stanbul"]; non-string truthy input has no .lower() and raises AttributeError.
Tokens must fold Turkish dotted İ and ASCII I to "i" (removing the combining
dot), stringify truthy non-str input safely, and keep ASCII/punctuation
controls unchanged.
"""
from __future__ import annotations

from atomzero.conversation_memory import _key, _stems, _tokens


# ---------------------------------------------------------------- defects

def test_defect_capital_dotted_i_istanbul():
    assert _tokens("\u0130stanbul") == ["istanbul"]


def test_defect_uppercase_dotted_i_word():
    assert _tokens("\u0130STANBUL") == ["istanbul"]


def test_defect_ascii_capital_i_word():
    assert _tokens("Istanbul") == ["istanbul"]


def test_defect_combining_dot_sequence():
    assert _tokens("i\u0307stanbul") == ["istanbul"]


def test_defect_mixed_turkish_and_ascii_capitals():
    assert _tokens("\u0130zmir I\u015f\u0131k") == ["izmir", "i\u015f\u0131k"]


def test_defect_non_string_truthy_input_no_raise():
    assert _tokens(123) == ["123"]


def test_defect_key_and_stems_fold_dotted_i():
    assert _key("\u0130stanbul Ankara") == "istanbul ankara"
    assert _stems("\u0130stanbul") == {"istan"}


# ---------------------------------------------------------------- controls

def test_falsy_inputs_return_empty():
    assert _tokens(None) == []
    assert _tokens(False) == []
    assert _tokens(0) == []
    assert _tokens("") == []


def test_ascii_tokens_unchanged():
    assert _tokens("Hello, World 42 foo_bar") == [
        "hello", "world", "42", "foo_bar"]


def test_punctuation_only_returns_empty():
    assert _tokens("... !!! ---") == []


def test_mixed_dotted_i_punctuation_and_digits():
    assert _tokens("\u0130stanbul-2, \u0130zmir_3") == [
        "istanbul", "2", "izmir_3"]


def test_key_limit_still_applies():
    text = "bir iki uc dort bes alti yedi sekiz dokuz on"
    assert _key(text, limit=3) == "bir iki uc"
