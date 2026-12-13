def insert_sorted(values, value):
    """Insert value into an already sorted list and return a new list."""
    result = list(values)
    index = 0
    while index < len(result) and result[index] <= value:
        index += 1
    result.insert(index, value)
    return result
