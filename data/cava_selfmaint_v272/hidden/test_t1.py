"""Hidden tests for knowledge_graph._clamp/build_graph non-finite bounds."""
from __future__ import annotations

import pytest

from atomzero.knowledge_graph import _clamp, build_graph


class _StubDocs:
    def __init__(self, chunks):
        self._chunks = chunks

    def chunks(self, limit=500):
        return self._chunks[:limit]


def _one_doc():
    return _StubDocs([{"chunk": "Ankara is in Turkey.", "source": "geo"}])


def _many_entities():
    return _StubDocs([
        {"chunk": f"Entity{i:03d} is local.", "source": f"s{i}"}
        for i in range(100)
    ])


def test_build_graph_limit_chunks_inf_falls_back_to_default():
    graph = build_graph(_one_doc(), limit_chunks=float("inf"))
    assert graph["stats"]["limit_chunks"] == 500
    assert graph["stats"]["chunks_scanned"] == 1
    assert graph["nodes"]


def test_build_graph_limit_chunks_negative_inf_falls_back_to_default():
    graph = build_graph(_one_doc(), limit_chunks=float("-inf"))
    assert graph["stats"]["limit_chunks"] == 500
    assert graph["stats"]["chunks_scanned"] == 1


def test_build_graph_min_edge_inf_falls_back_to_default():
    graph = build_graph(_one_doc(), min_edge=float("inf"))
    assert graph["stats"]["min_edge"] == 1
    assert graph["edges"]


def test_build_graph_max_entities_inf_falls_back_to_default():
    graph = build_graph(_many_entities(), max_entities=float("inf"))
    assert len(graph["nodes"]) == 80
    assert graph["stats"]["nodes"] == 80


def test_clamp_non_finite_floats_return_defaults():
    assert _clamp(float("inf"), 1, 5000, 500) == 500
    assert _clamp(float("-inf"), 1, 20, 1) == 1
    assert _clamp(float("inf"), 10, 300, 80) == 80


def test_control_default_graph_still_builds_nodes_and_edges():
    graph = build_graph(_one_doc())
    assert graph["stats"]["limit_chunks"] == 500
    assert graph["stats"]["min_edge"] == 1
    names = {node["name"] for node in graph["nodes"]}
    assert {"Ankara", "Turkey"} <= names
    assert graph["edges"]


def test_control_finite_out_of_range_bounds_are_clamped():
    graph = build_graph(
        _many_entities(), limit_chunks=9999, min_edge=999, max_entities=1)
    assert graph["stats"]["limit_chunks"] == 5000
    assert graph["stats"]["min_edge"] == 20
    assert len(graph["nodes"]) == 10


def test_control_string_and_nan_bounds_fall_back_to_defaults():
    graph = build_graph(
        _one_doc(), limit_chunks="bad", min_edge=None,
        max_entities=float("nan"))
    assert graph["stats"]["limit_chunks"] == 500
    assert graph["stats"]["min_edge"] == 1


def test_control_limit_chunks_caps_scanned_chunks():
    docs = _StubDocs([
        {"chunk": f"Topic{i} is here.", "source": f"s{i}"}
        for i in range(3)
    ])
    graph = build_graph(docs, limit_chunks=2)
    assert graph["stats"]["limit_chunks"] == 2
    assert graph["stats"]["chunks_scanned"] == 2


def test_control_missing_docs_error_and_empty_docs_report():
    with pytest.raises(ValueError):
        build_graph(None)
    graph = build_graph(_StubDocs([]))
    assert graph["stats"]["chunks_scanned"] == 0
    assert graph["nodes"] == []
    assert graph["edges"] == []
