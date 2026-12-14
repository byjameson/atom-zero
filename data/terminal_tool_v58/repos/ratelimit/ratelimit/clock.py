"""A manual clock for deterministic limiter tests."""


class ManualClock:
    """A clock that only moves when advanced."""

    def __init__(self, now=0.0):
        self.now = now

    def advance(self, seconds):
        """Move the clock forward and return the new time."""
        self.now += seconds
        return self.now
