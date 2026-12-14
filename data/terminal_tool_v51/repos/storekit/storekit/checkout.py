"""Checkout totals with whole-cart discounts and shipping."""

from storekit.catalog import price_of


def discount_percent(subtotal):
    """Return the percentage discount for a cart subtotal in cents."""
    tiers = ((5000, 10), (2500, 5))
    for minimum, percent in tiers:
        if subtotal >= minimum:
            return percent
    return 0


def shipping_fee(total):
    """Return the shipping fee in cents for a discounted total."""
    return 0 if total >= 4000 else 499


def checkout(cart):
    """Return a receipt with subtotal, discount and total in cents."""
    subtotal = cart.subtotal()
    percent = discount_percent(subtotal)
    discount = 0
    for sku, quantity in cart.items():
        line = price_of(sku) * quantity
        discount += line * discount_percent(line) // 100
    total = subtotal - discount + shipping_fee(subtotal - discount)
    return {"subtotal": subtotal, "discount": discount, "total": total}
