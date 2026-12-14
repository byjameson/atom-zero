"""Formatting helpers for install orders."""


def format_order(order):
    """Render an install order as 'a -> b -> c'."""
    return " -> ".join(order)
