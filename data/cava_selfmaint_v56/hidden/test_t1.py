import pytest
from atomzero.research_queue import ResearchQueue

def test_reject_with_save_failure(tmp_path, monkeypatch):
    queue = ResearchQueue(tmp_path / "queue.json")
    item = queue.add("topic one")
    item_id = item["id"]
    
    before_items = list(queue.items)
    
    def boom():
        raise OSError("disk full")
    
    monkeypatch.setattr(queue, "_save", boom)
    
    with pytest.raises(OSError):
        queue.reject(item_id)
    
    assert queue.items == before_items
    queue._reload()
    assert queue.items == before_items
