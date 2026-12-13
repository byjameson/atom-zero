def swap_pairs(items):
    """Swap each adjacent pair of items; keep a trailing item in place."""
    result = list(items)
    for index in range(0, len(result) - 1, 2):
        result[index], result[index + 1] = result[index + 1], result[index]
    return result
