import pytest

from cachekit.store import Cache


def test_get_returns_stored_value():
    cache = Cache(3)
    cache.set("alpha", 1)
    assert cache.get("alpha") == 1


def test_missing_key_raises_keyerror():
    cache = Cache(2)
    with pytest.raises(KeyError):
        cache.get("missing")


def test_update_existing_key_keeps_single_entry():
    cache = Cache(2)
    cache.set("alpha", 1)
    cache.set("alpha", 2)
    assert cache.get("alpha") == 2
    assert cache.keys() == ["alpha"]


def test_overflow_evicts_the_first_inserted_entry():
    cache = Cache(2)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)
    assert cache.keys() == ["b", "c"]


def test_overflow_keeps_the_newest_entries():
    cache = Cache(3)
    for key, value in [("a", 1), ("b", 2), ("c", 3), ("d", 4), ("e", 5)]:
        cache.set(key, value)
    assert cache.keys() == ["c", "d", "e"]
