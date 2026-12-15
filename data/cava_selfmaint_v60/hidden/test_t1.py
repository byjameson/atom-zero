import copy
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.knowledge_gaps import KnowledgeGapStore


def test_dismiss_save_failure_rolls_back(tmp_path, monkeypatch):
    gaps = KnowledgeGapStore(tmp_path / "gaps.json")
    gap = gaps.add("what is x")
    before = copy.deepcopy(gaps.items)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(gaps, "_save", boom)
    with pytest.raises(OSError):
        gaps.dismiss(gap["id"])
    assert gaps.items == before
    gaps._reload()
    assert gaps.items == before


def test_dismiss_success_persists(tmp_path):
    gaps = KnowledgeGapStore(tmp_path / "gaps.json")
    gap = gaps.add("what is x")
    dismissed = gaps.dismiss(gap["id"])
    assert dismissed["status"] == "dismissed"
    reloaded = KnowledgeGapStore(gaps.path)
    assert reloaded.get(gap["id"])["status"] == "dismissed"
