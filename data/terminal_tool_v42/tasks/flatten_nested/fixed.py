def flatten_nested(values):
    """Flatten arbitrarily nested lists into one list."""
    result = []
    for value in values:
        if isinstance(value, list):
            result.extend(flatten_nested(value))
        else:
            result.append(value)
    return result
