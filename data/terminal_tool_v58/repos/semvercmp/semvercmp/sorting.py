"""Version sorting."""

from semvercmp.parse import parse_version


def sort_versions(versions):
    """Return version strings sorted ascending."""
    return sorted(versions, key=parse_version)
