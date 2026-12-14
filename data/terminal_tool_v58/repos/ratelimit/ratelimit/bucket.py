"""Token bucket built on the refill policy."""

from ratelimit.policy import refill_tokens


class TokenBucket:
    """A token bucket that refills at a fixed rate."""

    def __init__(self, capacity, rate, tokens=None):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if rate <= 0:
            raise ValueError("rate must be positive")
        self.capacity = capacity
        self.rate = rate
        self.tokens = capacity if tokens is None else tokens
        self._last = 0.0

    def allow(self, cost=1, now=0.0):
        """Refill to now, then take cost tokens when available."""
        elapsed = now - self._last
        self.tokens = refill_tokens(self.tokens, elapsed, self.rate,
                                    self.capacity)
        self._last = now
        if cost <= self.tokens:
            self.tokens -= cost
            return True
        return False
