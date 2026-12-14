"""Kahn-style install ordering."""

from depsolve.errors import CycleError


def install_order(graph):
    """Return a dependency-first order, raising CycleError on a cycle."""
    indegree = {node: 0 for node in graph.nodes()}
    for before in graph.nodes():
        for after in graph.dependents(before):
            indegree[after] += 1
    ready = sorted(node for node, count in indegree.items() if count == 0)
    order = []
    while ready:
        node = ready.pop(0)
        order.append(node)
        for after in graph.dependents(node):
            indegree[after] -= 1
            if indegree[after] == 0:
                ready.append(after)
                ready.sort()
    if len(order) != len(indegree):
        raise CycleError("cycle detected")
    return order
