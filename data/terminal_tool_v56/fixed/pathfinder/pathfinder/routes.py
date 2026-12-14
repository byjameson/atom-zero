"""Route cost helpers for a weighted graph."""


def route_cost(graph, path):
    """Return the total cost of a path, raising ValueError if an edge is missing."""
    if len(path) < 2:
        return 0
    total = 0
    for index in range(len(path) - 1):
        current = path[index]
        nxt = path[index + 1]
        for target, weight in graph.neighbors(current):
            if target == nxt:
                total += weight
                break
        else:
            raise ValueError("no edge")
    return total


def cheapest_direct(graph, start, goal):
    """Return the cheapest direct edge weight from start to goal, or None."""
    best = None
    for target, weight in graph.neighbors(start):
        if target != goal:
            continue
        if best is None or weight < best:
            best = weight
    return best
