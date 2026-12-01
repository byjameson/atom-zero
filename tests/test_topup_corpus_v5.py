"""Corpus v5 top-up skip accounting."""

from __future__ import annotations

from research.topup_corpus_v5 import skip_docs_for


def test_skip_docs_adds_margin_to_manifest_docs() -> None:
    manifest = {"sources": {"fineweb_edu": {"docs": 1234}}}
    assert skip_docs_for(manifest, "fineweb_edu", 128) == 1362


def test_skip_docs_prefers_stream_docs_after_topup() -> None:
    manifest = {"sources": {"fineweb_edu": {"docs": 100, "stream_docs": 1128}}}
    assert skip_docs_for(manifest, "fineweb_edu", 0) == 1128


def test_skip_docs_missing_source_uses_margin() -> None:
    assert skip_docs_for({}, "fineweb_edu", 64) == 64


def test_skip_docs_negative_margin_is_clamped() -> None:
    manifest = {"sources": {"fineweb_edu": {"docs": 10}}}
    assert skip_docs_for(manifest, "fineweb_edu", -5) == 10
