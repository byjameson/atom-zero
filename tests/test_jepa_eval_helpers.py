"""Regression tests for JEPA retrieval evaluation helpers."""
import pytest

from research.jepa_vs_lexical_rerank import (
    best_source_ranks, default_start, resolve_window_scoring,
    training_overlap)


def test_resolve_window_scoring_modes():
    assert resolve_window_scoring({"window_loss": True}) is True
    assert resolve_window_scoring({"chunk_windows": True}) is False
    assert resolve_window_scoring({"chunk_windows": True}, "max") is True
    assert resolve_window_scoring({"window_loss": True}, "mean") is False
    assert resolve_window_scoring({"scoring": "max_window"}) is True
    with pytest.raises(ValueError):
        resolve_window_scoring({}, "bogus")


def test_default_start_uses_recorded_training_size():
    assert default_start({"documents": 600, "limit_docs": 600}) == 600
    assert default_start({"documents": 300}) == 300
    assert default_start({}) == 300


def test_training_overlap_reports_recorded_sources(tmp_path):
    path = tmp_path / "docs" / "A.md"
    path.parent.mkdir()
    path.write_text("x", encoding="utf-8")
    assert training_overlap({"documents": 300}, [path], tmp_path) is None
    assert training_overlap(
        {"training_sources": ["docs/A.md"]}, [path], tmp_path
    ) == ["docs/A.md"]
    assert training_overlap(
        {"training_sources": ["docs/B.md"]}, [path], tmp_path) == []


def test_best_source_ranks_keeps_best_chunk_per_source():
    ranked = [
        {"source": "a", "jepa_score": 0.2},
        {"source": "b", "jepa_score": 0.8},
        {"source": "a", "jepa_score": 0.9},
    ]
    ranks, scores = best_source_ranks(ranked)
    assert ranks == {"a": 0, "b": 1}
    assert scores == {"a": 0.9, "b": 0.8}
