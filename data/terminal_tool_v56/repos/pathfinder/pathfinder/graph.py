"""Directed weighted graph."""


class Graph:
    """Adjacency lists of (target, weight) pairs."""

    def __init__(self):
        self._edges = {}

    def add_edge(self, source, target, weight):
        """Add a directed edge, rejecting negative weights."""
        if weight < 0:
            raise ValueError("weight must be non-negative")
        self._edges.setdefault(source, []).append((target, weight))
        self._edges.setdefault(target, [])

    def neighbors(self, node):
        """Return the outgoing (target, weight) pairs for node."""
        return list(self._edges.get(node, []))
