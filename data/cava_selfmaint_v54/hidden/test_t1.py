import pytest
from atomzero.feedback import FeedbackStore

def test_approve_failure(tmp_path, monkeypatch):
    store = FeedbackStore(tmp_path / "feedback.json")
    item = store.add("user text", "assistant text")
    item_id = item["id"]
    
    before_items = list(store.items)
    
    def boom():
        raise OSError("disk full")
    
    monkeypatch.setattr(store, "_save", boom)
    
    with pytest.raises(OSError):
        store.approve(item_id)
    
    # Check that the item's status has not changed in memory
    updated_item = next((i for i in store.items if i["id"] == item_id), None)
    assert updated_item["status"] == "pending"
    
    # Reload from disk to check the on-disk state
    store._reload()
    reloaded_items = list(store.items)
    reloaded_item = next((i for i in reloaded_items if i["id"] == item_id), None)
    assert reloaded_item["status"] == "pending"
    
    # Ensure the items list remains unchanged
    assert store.items == before_items
