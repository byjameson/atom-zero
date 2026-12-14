"""Dependency resolver errors."""


class CycleError(ValueError):
    """Raised when the dependency graph contains a cycle."""
