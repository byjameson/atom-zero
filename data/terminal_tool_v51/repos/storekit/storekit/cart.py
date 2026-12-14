"""Shopping cart built on the catalog."""

from storekit.catalog import price_of


class Cart:
    """A quantity per SKU with add, remove and subtotal operations."""

    def __init__(self):
        self._items = {}

    def add(self, sku, quantity=1):
        """Add quantity units of sku, rejecting non-positive quantities."""
        if quantity < 1:
            raise ValueError("quantity must be positive")
        price_of(sku)
        self._items[sku] = self._items.get(sku, 0) + quantity

    def remove(self, sku, quantity=1):
        """Remove quantity units of sku, dropping the line when it empties."""
        if sku not in self._items:
            raise KeyError(sku)
        if quantity >= self._items[sku]:
            del self._items[sku]
        else:
            self._items[sku] -= quantity

    def items(self):
        """Return (sku, quantity) pairs sorted by SKU."""
        return sorted(self._items.items())

    def subtotal(self):
        """Return the cart subtotal in cents."""
        return sum(price_of(sku) * quantity
                   for sku, quantity in self._items.items())
