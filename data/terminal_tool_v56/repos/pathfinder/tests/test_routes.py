import pytest

from pathfinder.graph import Graph
from pathfinder.routes import cheapest_direct, route_cost


def test_add_edge_rejects_negative_weight():
    graph = Graph()
    with pytest.raises(ValueError):
        graph.add_edge("a", "b", -1)


def test_route_cost_sums_each_leg():
    graph = Graph()
    graph.add_edge("a", "b", 2)
    graph.add_edge("b", "c", 3)
    assert route_cost(graph, ["a", "b", "c"]) == 5


def test_cheapest_direct_picks_minimum_weight():
    graph = Graph()
    graph.add_edge("a", "b", 7)
    graph.add_edge("a", "b", 3)
    graph.add_edge("a", "b", 5)
    assert cheapest_direct(graph, "a", "b") == 3


def test_cheapest_direct_returns_none_without_edge():
    graph = Graph()
    graph.add_edge("a", "c", 2)
    assert cheapest_direct(graph, "a", "b") is None
