"""Version string parsing."""


def parse_version(text):
    """Parse 'X.Y.Z' into three integers."""
    parts = text.strip().split(".")
    if len(parts) != 3:
        raise ValueError("expected X.Y.Z")
    return tuple(int(part) for part in parts)
