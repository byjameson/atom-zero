def running_max(values):
    """Return the cumulative maximum after each value."""
    result = []
    current = None
    for value in values:
        current = value if current is None else max(current, value)
        result.append(current)
    return result
