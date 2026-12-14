def next_greater(values):
    """Return the next greater value to the right, or -1 when none exists."""
    result = [-1] * len(values)
    pending = []
    for index, value in enumerate(values):
        while pending and values[pending[-1]] < value:
            result[pending.pop()] = value
        pending.append(index)
    return result
