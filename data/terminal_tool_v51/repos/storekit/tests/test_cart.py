import pytest

from storekit.cart import Cart


def test_add_and_remove_updates_items():
    cart = Cart()
    cart.add("apple", 2)
    cart.add("bread")
    cart.add("apple", 3)
    assert cart.items() == [("apple", 5), ("bread", 1)]
    cart.remove("apple", 2)
    assert cart.items() == [("apple", 3), ("bread", 1)]
    cart.remove("bread")
    assert cart.items() == [("apple", 3)]


def test_positive_quantity_required():
    cart = Cart()
    with pytest.raises(ValueError):
        cart.add("apple", 0)
