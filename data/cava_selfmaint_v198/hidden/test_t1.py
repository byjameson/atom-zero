"""Hidden tests for contradictions.extract_claims long-source scan."""
from __future__ import annotations

import pytest

from atomzero.contradictions import compare_sources, extract_claims
from atomzero.doc_memory import DocMemory


def _crowded_docs(target_title="Target"):
    docs = DocMemory(":memory:")
    blocks = [{
        "text": "Filler sentence about a local archive.",
        "page": None,
        "section": "",
    }] * 5001
    assert docs.add_blocks("filler.txt", blocks, title="Filler") == 5001
    assert docs.add_blocks(
        "target.txt",
        [{"text": "The warranty period is 24 months.",
          "page": 7, "section": "Warranty"}],
        title=target_title,
    ) == 1
    return docs


def test_extract_claims_finds_a_source_after_the_generic_chunk_scan():
    docs = _crowded_docs()
    try:
        claims = extract_claims(docs, "target.txt")
        assert len(claims) == 1
        claim = claims[0]
        assert claim["text"] == "The warranty period is 24 months."
        assert claim["source"] == "target.txt"
        assert claim["title"] == "Target"
        assert claim["page"] == 7
        assert claim["section"] == "Warranty"
        assert claim["measures"] == ["months:24"]
        assert claim["topic_terms"]
    finally:
        docs.close()


def test_compare_sources_with_an_explicit_late_source():
    docs = _crowded_docs()
    try:
        docs.add_text("early.txt", "The warranty period is 36 months.",
                      title="Early")
        result = compare_sources(docs, "early.txt", "target.txt")
        assert result["summary"]["conflict_count"] >= 1
        assert result["summary"]["numeric_mismatch"] >= 1
        assert any("numeric_mismatch" in conflict["reasons"]
                   for conflict in result["conflicts"])
    finally:
        docs.close()


def test_control_short_source_claims_are_unchanged():
    docs = DocMemory(":memory:")
    try:
        docs.add_text("short.txt", "The launch code is L-7781.",
                      title="Short")
        claims = extract_claims(docs, "short.txt")
        assert len(claims) == 1
        assert claims[0]["source"] == "short.txt"
        assert claims[0]["title"] == "Short"
        assert claims[0]["codes"] == ["l-7781"]
    finally:
        docs.close()


def test_control_missing_source_still_raises_and_empty_source_rejected():
    docs = _crowded_docs()
    try:
        with pytest.raises(ValueError, match="source not found: missing.txt"):
            extract_claims(docs, "missing.txt")
        with pytest.raises(ValueError, match="source is required"):
            extract_claims(docs, "   ")
    finally:
        docs.close()


class _FakeDocs:
    def __init__(self, rows):
        self.rows = rows

    def chunks(self, limit=5000):
        return list(self.rows[:limit])


def test_control_fake_docs_without_source_evidence_still_scan_chunks():
    fake = _FakeDocs([{
        "chunk": "The warranty period is 24 months.",
        "source": "fake.txt",
        "title": "Fake",
        "page": 2,
        "section": "Terms",
    }])
    claims = extract_claims(fake, "fake.txt")
    assert len(claims) == 1
    assert claims[0]["source"] == "fake.txt"
    assert claims[0]["page"] == 2
