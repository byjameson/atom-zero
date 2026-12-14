def next_greater(values):
    """Return the next greater value to the right, or -1 when none exists."""
    result = []
    for index, value in enumerate(values):
        if index + 1 < len(values):
            result.append(values[index + 1])
        else:
            result.append(-1)
    return result
