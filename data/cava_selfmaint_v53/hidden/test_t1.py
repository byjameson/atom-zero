import pytest
from atomzero.research_queue import ResearchQueue

def test_approve_failure(tmp_path, monkeypatch):
    queue = ResearchQueue(tmp_path / "queue.json")
    item = queue.add("topic one")
    item_id = item["id"]
    
    before_items = list(queue.items)
    
    def boom():
        raise OSError("disk full")
    
    monkeypatch.setattr(queue, "_save", boom)
    
    with pytest.raises(OSError):
        queue.approve(item_id)
    
    # Check that the items in memory are unchanged
    assert list(queue.items) == before_items
    
    # Reload from disk and check that the items on disk are also unchanged
    queue._reload()
    assert list(queue.items) == before_items
