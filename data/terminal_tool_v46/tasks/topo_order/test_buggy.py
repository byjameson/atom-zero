import pytest

from buggy import topo_order


def test_reverse_chain():
    assert topo_order(3, [(1, 0), (2, 1)]) == [2, 1, 0]


def test_diamond():
    assert topo_order(4, [(0, 2), (1, 2), (2, 3)]) == [0, 1, 2, 3]


def test_no_edges():
    assert topo_order(3, []) == [0, 1, 2]


def test_cycle_rejected():
    with pytest.raises(ValueError):
        topo_order(2, [(0, 1), (1, 0)])


def test_heap_order():
    edges = [(3, 0), (1, 0), (2, 1), (2, 3), (4, 2)]
    assert topo_order(5, edges) == [4, 2, 1, 3, 0]
