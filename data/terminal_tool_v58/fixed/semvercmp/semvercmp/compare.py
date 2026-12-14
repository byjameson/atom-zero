"""Version comparison."""

from semvercmp.parse import parse_version


def compare_versions(left, right):
    """Return -1, 0 or 1 comparing semantic versions."""
    left_parts = parse_version(left)
    right_parts = parse_version(right)
    for left_part, right_part in zip(left_parts, right_parts):
        if left_part < right_part:
            return -1
        if left_part > right_part:
            return 1
    return 0
