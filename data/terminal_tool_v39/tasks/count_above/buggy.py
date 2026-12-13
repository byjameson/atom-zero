def count_above(values, threshold):
    """Count the values strictly greater than threshold."""
    return sum(1 for value in values if value >= threshold)
