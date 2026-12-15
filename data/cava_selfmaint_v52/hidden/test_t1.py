import pytest
from atomzero.feedback import FeedbackStore

def test_reject_save_failure(tmp_path, monkeypatch):
    store = FeedbackStore(tmp_path / "feedback.json")
    item = store.add("user text", "assistant text")
    item_id = item["id"]
    
    before_items = list(store.items)
    
    def boom():
        raise OSError("disk full")
    
    monkeypatch.setattr(store, "_save", boom)
    
    with pytest.raises(OSError):
        store.reject(item_id)
    
    # Ensure items are unchanged in memory
    assert store.items == before_items
    
    # Reload from disk to ensure items are unchanged on disk
    store._reload()
    assert store.items == before_items
