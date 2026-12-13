def find_index(values, target):
    """Return the first index of target, or -1 when absent."""
    try:
        return values.index(target)
    except ValueError:
        return -1
