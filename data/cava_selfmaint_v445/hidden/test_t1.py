"""Hidden audit71 tests: claims._hit_context None metadata coercion.

Target: atomzero/claims.py::_hit_context(). Defaults from .get(key, "") only
apply to absent keys; explicit None/0/False become literal "None"/"0"/"False"
strings in evidence context. A claim containing "none"/"false" then gets false
weak support/evidence from a hit with no term overlap. None/0/False metadata
must contribute empty strings; valid text and link_evidence behavior stay
unchanged. CPU-only, deterministic.
"""
from __future__ import annotations

from atomzero.claims import _hit_context, link_evidence


def _claim(text):
    return [{"claim_id": "c1", "text": text}]


def _hit(**overrides):
    base = {
        "source": "note.md",
        "title": "Launch",
        "section": "Codes",
        "page": 3,
        "chunk": "The launch code is L-7781.",
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------- defects

def test_defect_none_title_section_do_not_become_none_strings():
    assert _hit_context(
        {"title": None, "section": None, "chunk": "C"}) == "C"


def test_defect_zero_and_false_metadata_do_not_become_strings():
    assert _hit_context(
        {"title": 0, "section": False, "chunk": "C"}) == "C"


def test_defect_none_chunk_returns_empty_context():
    assert _hit_context({"chunk": None}) == ""
    assert _hit_context({"title": None, "chunk": None}) == ""


def test_defect_link_evidence_none_metadata_claim_none_unsupported():
    result = link_evidence(
        _claim("alpha beta none"),
        [_hit(title=None, section=None)])
    assert result[0]["support"] == 0.0
    assert result[0]["status"] == "unsupported"
    assert result[0]["evidence"] is None


def test_defect_link_evidence_false_zero_metadata_claim_false_unsupported():
    result = link_evidence(
        _claim("alpha beta false"),
        [_hit(title=False, section=0)])
    assert result[0]["support"] == 0.0
    assert result[0]["status"] == "unsupported"
    assert result[0]["evidence"] is None


# ---------------------------------------------------------------- controls

def test_control_empty_string_metadata_same_as_none_metadata():
    bad = link_evidence(
        _claim("alpha beta none"),
        [_hit(title=None, section=None)])
    empty = link_evidence(
        _claim("alpha beta none"),
        [_hit(title="", section="")])
    assert bad[0]["support"] == empty[0]["support"] == 0.0
    assert bad[0]["status"] == empty[0]["status"] == "unsupported"
    assert bad[0]["evidence"] is None and empty[0]["evidence"] is None


def test_control_valid_string_metadata_joined_in_order():
    assert _hit_context(
        {"title": "T", "section": "S", "chunk": "C"}) == "T S C"


def test_control_missing_keys_return_empty_context():
    assert _hit_context({}) == ""
    assert _hit_context({"title": "Only title"}) == "Only title"


def test_control_valid_hit_still_links_evidence():
    result = link_evidence(
        _claim("The Skyline battery lasts 8 hours."),
        [_hit(source="battery.md", title="Battery", section="Runtime",
              page=7,
              chunk="Under normal load the Skyline battery lasts 8 hours.")])
    item = result[0]
    assert item["status"] == "supported"
    assert item["support"] >= 0.45
    assert item["evidence"]["source"] == "battery.md"
    assert item["evidence"]["title"] == "Battery"
    assert item["evidence"]["section"] == "Runtime"
    assert item["evidence"]["page"] == 7


def test_control_none_metadata_hit_does_not_hide_valid_hit():
    result = link_evidence(
        [_claim("alpha beta gamma delta")],
        [_hit(title=None, section=None, chunk="unrelated text"),
         _hit(title="Good", section="Part",
              chunk="alpha beta gamma delta")])
    assert result[0]["status"] == "supported"
    assert result[0]["evidence"]["title"] == "Good"


def test_control_non_string_and_blank_chunks_still_skipped():
    result = link_evidence(
        _claim("alpha beta gamma"),
        [_hit(chunk=None), _hit(chunk="   "), _hit(chunk=["alpha"])])
    assert result[0]["support"] == 0.0
    assert result[0]["status"] == "unsupported"
    assert result[0]["evidence"] is None
