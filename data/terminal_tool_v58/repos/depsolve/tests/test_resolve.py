import pytest

from depsolve.errors import CycleError
from depsolve.graph import DependencyGraph
from depsolve.resolve import install_order


def test_dependencies_come_before_dependents():
    graph = DependencyGraph()
    graph.add_dependency("a", "b")
    graph.add_dependency("a", "c")
    graph.add_dependency("b", "d")
    graph.add_dependency("c", "d")
    assert install_order(graph) == ["a", "b", "c", "d"]


def test_independent_nodes_are_sorted():
    graph = DependencyGraph()
    graph.add_dependency("b", "c")
    graph.add_dependency("a", "c")
    assert install_order(graph) == ["a", "b", "c"]


def test_cycle_is_rejected():
    graph = DependencyGraph()
    graph.add_dependency("a", "b")
    graph.add_dependency("b", "a")
    with pytest.raises(CycleError):
        install_order(graph)


def test_empty_graph_returns_empty():
    assert install_order(DependencyGraph()) == []


def test_single_node_graph():
    graph = DependencyGraph()
    graph.add_node("a")
    assert install_order(graph) == ["a"]
