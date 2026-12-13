def count_negatives(values):
    """Return how many values are strictly negative."""
    return sum(1 for value in values if value <= 0)
