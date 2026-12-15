import pytest
from atomzero.knowledge_gaps import KnowledgeGapStore

def test_mark_proposed_failure(tmp_path, monkeypatch):
    gaps = KnowledgeGapStore(tmp_path / "gaps.json")
    gap = gaps.add("what is x")
    gap_id = gap["id"]
    
    before_items = list(gaps.items)
    
    def boom():
        raise OSError("disk full")
    
    monkeypatch.setattr(gaps, "_save", boom)
    
    with pytest.raises(OSError):
        gaps.mark_proposed(gap_id, 'r1')
    
    assert gaps.items == before_items
    
    gaps._reload()
    assert gaps.items == before_items
