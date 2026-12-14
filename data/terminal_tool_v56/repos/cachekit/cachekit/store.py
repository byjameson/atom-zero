"""Bounded cache built on the eviction helper."""

from cachekit.evict import oldest_key


class Cache:
    """A small insertion-ordered cache with a hard capacity."""

    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.entries = {}
        self._order = 0

    def set(self, key, value):
        """Store value, evicting the oldest entry on overflow."""
        if key in self.entries:
            _, order = self.entries[key]
        else:
            self._order += 1
            order = self._order
        self.entries[key] = (value, order)
        while len(self.entries) > self.capacity:
            victim = oldest_key(self.entries)
            del self.entries[victim]

    def get(self, key):
        """Return the stored value, raising KeyError when absent."""
        if key not in self.entries:
            raise KeyError(key)
        return self.entries[key][0]

    def keys(self):
        """Return keys from oldest to newest."""
        return [key for key, _ in
                sorted(self.entries.items(), key=lambda item: item[1][1])]
