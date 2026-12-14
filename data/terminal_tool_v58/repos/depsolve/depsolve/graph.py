"""Directed dependency graph."""


class DependencyGraph:
    """Nodes and before/after dependency edges."""

    def __init__(self):
        self._edges = {}

    def add_node(self, node):
        """Register a node with no dependents yet."""
        self._edges.setdefault(node, set())

    def add_dependency(self, before, after):
        """Record that before must come before after."""
        self.add_node(before)
        self.add_node(after)
        self._edges[before].add(after)

    def nodes(self):
        """Return all registered nodes."""
        return list(self._edges)

    def dependents(self, node):
        """Return the sorted nodes that depend on node."""
        return sorted(self._edges.get(node, ()))
