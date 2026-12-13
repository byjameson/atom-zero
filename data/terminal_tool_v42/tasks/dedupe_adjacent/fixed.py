def dedupe_adjacent(values):
    """Remove consecutive duplicate values, keeping order."""
    result = []
    for value in values:
        if not result or result[-1] != value:
            result.append(value)
    return result
