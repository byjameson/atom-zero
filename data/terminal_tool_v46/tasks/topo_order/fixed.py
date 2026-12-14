import heapq


def topo_order(nodes, edges):
    """Return a topological order, or raise ValueError when a cycle exists."""
    graph = {node: [] for node in range(nodes)}
    indegree = [0] * nodes
    for before, after in edges:
        graph[before].append(after)
        indegree[after] += 1
    ready = [node for node in range(nodes) if indegree[node] == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        node = heapq.heappop(ready)
        order.append(node)
        for after in graph[node]:
            indegree[after] -= 1
            if indegree[after] == 0:
                heapq.heappush(ready, after)
    if len(order) != nodes:
        raise ValueError("cycle detected")
    return order
