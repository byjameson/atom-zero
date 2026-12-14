"""Ring buffer built on the index helper."""

from ringlog.index import advance


class RingBuffer:
    """A fixed-capacity buffer that overwrites the oldest item."""

    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._data = [None] * capacity
        self._items = []
        self._head = 0

    def push(self, item):
        """Append item, overwriting the oldest entry when full."""
        self._data[self._head] = item
        self._items.append(item)
        self._head = advance(self._head, self.capacity)
        if len(self._items) > self.capacity:
            self._items.pop(0)

    def to_list(self):
        """Return current items from oldest to newest."""
        return list(self._items)

    def __len__(self):
        return len(self._items)
