"""Hidden audit72 tests: claims._claim_text None/False/0 coercion.

Target: atomzero/claims.py::_claim_text(). `.get("text", "")` turns explicit
None/False/0 claim text into literal "None"/"False"/"0"; link_evidence then
marks such claims supported with support 1.0 against any chunk containing
that word. Falsy text metadata must fold to empty text; missing/valid strings,
truthy numeric coercion and evidence behavior stay unchanged. CPU-only.
"""
from __future__ import annotations

from atomzero.claims import _claim_identifier, _claim_text, link_evidence


# ---------------------------------------------------------------- defects

def test_defect_none_text_returns_empty():
    assert _claim_text({"text": None}) == ""


def test_defect_false_and_zero_text_return_empty():
    assert _claim_text({"text": False}) == ""
    assert _claim_text({"text": 0}) == ""


def test_defect_none_claim_not_supported_by_none_word_hit():
    result = link_evidence(
        [{"text": None}], [{"chunk": "none", "source": "s.md"}])[0]
    assert result["text"] == ""
    assert result["support"] == 0.0
    assert result["status"] == "unsupported"
    assert result["evidence"] is None


def test_defect_false_and_zero_claims_not_supported_by_metadata_words():
    for value, chunk in ((False, "false"), (0, "0")):
        result = link_evidence(
            [{"text": value}], [{"chunk": chunk, "source": "s.md"}])[0]
        assert result["text"] == ""
        assert result["support"] == 0.0
        assert result["status"] == "unsupported"
        assert result["evidence"] is None


def test_defect_none_identifier_matches_empty_identifier():
    assert _claim_identifier({"text": None}, 0) == \
        _claim_identifier({"text": ""}, 0)


def test_defect_mixed_none_and_valid_claim_keeps_valid_supported():
    linked = link_evidence(
        [{"text": None},
         {"text": "The Skyline battery lasts 8 hours."}],
        [{"source": "battery.md", "title": "Battery", "section": "Runtime",
          "page": 7,
          "chunk": "The Skyline battery lasts 8 hours."}])
    assert linked[0]["status"] == "unsupported"
    assert linked[0]["evidence"] is None
    assert linked[1]["status"] == "supported"
    assert linked[1]["evidence"]["source"] == "battery.md"


# ---------------------------------------------------------------- controls

def test_control_missing_text_still_empty():
    assert _claim_text({}) == ""


def test_control_valid_string_text_preserved_exactly():
    assert _claim_text({"text": " alpha beta "}) == " alpha beta "
    assert _claim_text("  hello  ") == "  hello  "


def test_control_truthy_numeric_text_still_stringified():
    assert _claim_text({"text": 123}) == "123"


def test_control_non_dict_falsy_claims_empty():
    assert _claim_text(None) == ""
    assert _claim_text(False) == ""
    assert _claim_text(0) == ""
    assert _claim_text("") == ""


def test_control_explicit_empty_string_unsupported_evidence_none():
    result = link_evidence(
        [{"text": ""}], [{"chunk": "hello", "source": "s.md"}])[0]
    assert result["support"] == 0.0
    assert result["status"] == "unsupported"
    assert result["evidence"] is None
