import copy
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.knowledge_gaps import KnowledgeGapStore


def _store_with_gap(tmp_path):
    gaps = KnowledgeGapStore(tmp_path / "gaps.json")
    gap = gaps.add("what is x")
    return gaps, gap["id"]


def test_mark_known_save_failure_rolls_back(tmp_path, monkeypatch):
    gaps, gap_id = _store_with_gap(tmp_path)
    before = copy.deepcopy(gaps.items)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(gaps, "_save", boom)
    with pytest.raises(OSError):
        gaps.mark_known(gap_id, "doc")
    assert gaps.items == before
    gaps._reload()
    assert gaps.items == before


def test_mark_learned_save_failure_rolls_back(tmp_path, monkeypatch):
    gaps, gap_id = _store_with_gap(tmp_path)
    before = copy.deepcopy(gaps.items)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(gaps, "_save", boom)
    with pytest.raises(OSError):
        gaps.mark_learned(gap_id, "teacher.md", teacher="t", model="m")
    assert gaps.items == before


def test_mark_known_success_persists(tmp_path):
    gaps, gap_id = _store_with_gap(tmp_path)
    resolved = gaps.mark_known(gap_id, "doc")
    assert resolved["status"] == "known"
    assert resolved["source"] == "doc"
    reloaded = KnowledgeGapStore(gaps.path)
    row = reloaded.get(gap_id)
    assert row["status"] == "known"
    assert row["source"] == "doc"
