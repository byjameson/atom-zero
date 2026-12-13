def product_of_list(values):
    """Return the product of the values, or 1 for an empty list."""
    result = 1
    for value in values:
        result *= value
    return result
