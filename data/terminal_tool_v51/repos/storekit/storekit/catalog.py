"""Product catalog keyed by SKU."""

CATALOG = {
    "apple": 50,
    "bread": 325,
    "milk": 180,
    "coffee": 799,
}


def price_of(sku):
    """Return the unit price in cents, raising KeyError for unknown SKUs."""
    return CATALOG[sku]


def available_skus():
    """Return the SKUs in alphabetical order."""
    return sorted(CATALOG)
