def group_by_parity(values):
    """Group values into even and odd lists, preserving order."""
    groups = {"even": [], "odd": []}
    for value in values:
        key = "even" if value % 2 == 0 else "odd"
        groups[key].append(value)
    return groups
