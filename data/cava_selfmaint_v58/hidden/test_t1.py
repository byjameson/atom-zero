import copy
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.knowledge_gaps import KnowledgeGapStore


def _store(tmp_path):
    return KnowledgeGapStore(tmp_path / "gaps.json")


def test_add_new_gap_save_failure_rolls_back(tmp_path, monkeypatch):
    gaps = _store(tmp_path)
    before = copy.deepcopy(gaps.items)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(gaps, "_save", boom)
    with pytest.raises(OSError):
        gaps.add("what is x")
    assert gaps.items == before
    gaps._reload()
    assert gaps.items == before


def test_add_duplicate_save_failure_rolls_back(tmp_path, monkeypatch):
    gaps = _store(tmp_path)
    gaps.add("what is x")
    before = copy.deepcopy(gaps.items)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(gaps, "_save", boom)
    with pytest.raises(OSError):
        gaps.add("  WHAT is x  ", session_id="s2")
    assert gaps.items == before
    gaps._reload()
    assert gaps.items == before


def test_add_success_dedupes_and_persists(tmp_path):
    gaps = _store(tmp_path)
    first = gaps.add("what is x")
    assert first["status"] == "pending"
    second = gaps.add("  what is x  ", session_id="s2")
    assert second["id"] == first["id"]
    assert second["count"] == 2
    reloaded = KnowledgeGapStore(gaps.path)
    assert len(reloaded.items) == 1
    assert reloaded.items[0]["count"] == 2
