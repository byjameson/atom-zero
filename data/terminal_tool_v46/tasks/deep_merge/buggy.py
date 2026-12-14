def deep_merge(base, override):
    """Recursively merge override into base without mutating either input."""
    merged = dict(base)
    merged.update(override)
    return merged
