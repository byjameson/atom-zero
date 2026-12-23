"""Hidden tests for claims.link_evidence non-string chunk handling."""
from __future__ import annotations

from atomzero.claims import link_evidence


def test_none_chunk_is_not_evidence():
    result = link_evidence(
        [{"claim_id": "c1", "text": "The value is none."}],
        [{"source": "s.md", "chunk": None}])
    assert result[0]["support"] == 0.0
    assert result[0]["status"] == "unsupported"
    assert result[0]["evidence"] is None


def test_non_string_chunk_is_skipped():
    result = link_evidence(
        [{"claim_id": "c1",
          "text": "The Skyline battery lasts 8 hours."}],
        [{"source": "b.md",
          "chunk": ["The Skyline battery lasts 8 hours."]}])
    assert result[0]["status"] == "unsupported"
    assert result[0]["evidence"] is None


def test_blank_chunk_is_skipped():
    result = link_evidence(
        [{"claim_id": "c1", "text": "The value is none."}],
        [{"source": "s.md", "chunk": "   "}])
    assert result[0]["status"] == "unsupported"
    assert result[0]["evidence"] is None


def test_valid_chunk_still_supports_claim():
    result = link_evidence(
        [{"claim_id": "c1",
          "text": "The Skyline battery lasts 8 hours."}],
        [{"source": "b.md",
          "chunk": "The Skyline battery lasts 8 hours."}])
    assert result[0]["status"] == "supported"
    assert result[0]["evidence"]["source"] == "b.md"
    assert "Skyline" in result[0]["evidence"]["snippet"]


def test_none_chunk_does_not_hide_valid_hit():
    result = link_evidence(
        [{"claim_id": "c1",
          "text": "The Skyline battery lasts 8 hours."}],
        [{"source": "bad.md", "chunk": None},
         {"source": "good.md",
          "chunk": "The Skyline battery lasts 8 hours."}])
    assert result[0]["status"] == "supported"
    assert result[0]["evidence"]["source"] == "good.md"
