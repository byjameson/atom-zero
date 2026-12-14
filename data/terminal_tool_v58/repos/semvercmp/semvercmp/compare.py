"""Version comparison."""

from semvercmp.parse import parse_version


def compare_versions(left, right):
    """Return -1, 0 or 1 comparing semantic versions."""
    left_parts = parse_version(left)
    right_parts = parse_version(right)
    result = 0
    for left_part, right_part in zip(left_parts, right_parts):
        if left_part < right_part:
            result = -1
        elif left_part > right_part:
            result = 1
    return result
