"""Minimum-version range checks."""

from semvercmp.compare import compare_versions


def satisfies(version, minimum):
    """Return True when version is at least minimum."""
    return compare_versions(version, minimum) >= 0
