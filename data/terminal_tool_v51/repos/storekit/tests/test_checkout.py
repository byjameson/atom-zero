from storekit.cart import Cart
from storekit.checkout import checkout


def test_small_cart_has_no_discount_but_pays_shipping():
    cart = Cart()
    cart.add("coffee", 2)
    cart.add("bread", 1)
    cart.add("milk", 2)
    assert checkout(cart) == {"subtotal": 2283, "discount": 0, "total": 2782}


def test_mid_tier_discount_applies_to_whole_cart():
    cart = Cart()
    cart.add("coffee", 3)
    cart.add("bread", 1)
    assert checkout(cart) == {"subtotal": 2722, "discount": 136, "total": 3085}


def test_top_tier_gets_free_shipping():
    cart = Cart()
    cart.add("coffee", 6)
    cart.add("bread", 1)
    assert checkout(cart) == {"subtotal": 5119, "discount": 511, "total": 4608}
