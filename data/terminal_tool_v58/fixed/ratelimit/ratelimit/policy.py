"""Token refill policy."""


def refill_tokens(tokens, elapsed, rate, capacity):
    """Return tokens after elapsed seconds at rate tokens/second, capped."""
    added = elapsed * rate
    if added > capacity:
        added = capacity
    return min(tokens + added, capacity)
