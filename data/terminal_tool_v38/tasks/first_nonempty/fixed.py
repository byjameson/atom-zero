def first_nonempty(strings):
    """Return the first non-empty string, or an empty string."""
    return next((value for value in strings if value), "")
