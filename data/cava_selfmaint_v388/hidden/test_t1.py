"""Hidden tests for knowledge_graph.build_graph Turkish dotted-I identity.

Defect: extract_entities de-duplicates entities with morphology.turkish_lower
so dotted capital I and ASCII I spellings are the same entity, but build_graph
used plain str.lower() for node keys, edge keys, sorting and node ids. Python
lower() turns "İ" into "i" plus a combining dot, so the same entity appearing
with both spellings across chunks became two separate nodes/edges instead of
one aggregated node.
"""
from __future__ import annotations

from atomzero.knowledge_graph import build_graph


class _StubDocs:
    def __init__(self, chunks):
        self._chunks = chunks

    def chunks(self, limit=500):
        return self._chunks[:limit]


def _nodes_by_id(graph):
    return {node["id"]: node for node in graph["nodes"]}


def test_dotted_and_ascii_istanbul_merge_into_one_node():
    docs = _StubDocs([
        {"chunk": "İstanbul and Ankara are cities.", "source": "a"},
        {"chunk": "Istanbul and Ankara are cities.", "source": "b"},
    ])
    graph = build_graph(docs)
    nodes = _nodes_by_id(graph)
    assert len(nodes) == 2
    assert "istanbul" in nodes
    assert "i\u0307stanbul" not in nodes
    assert nodes["istanbul"]["name"] == "İstanbul"
    assert nodes["istanbul"]["mentions"] == 2
    assert nodes["istanbul"]["sources"] == 2


def test_dotted_and_ascii_istanbul_edges_merge():
    docs = _StubDocs([
        {"chunk": "İstanbul and Ankara are cities.", "source": "a"},
        {"chunk": "Istanbul and Ankara are cities.", "source": "b"},
    ])
    graph = build_graph(docs)
    assert len(graph["edges"]) == 1
    edge = graph["edges"][0]
    assert edge["source"] == "Ankara"
    assert edge["target"] == "İstanbul"
    assert edge["weight"] == 2
    assert edge["sources"] == 2


def test_ascii_first_then_dotted_keeps_first_spelling():
    docs = _StubDocs([
        {"chunk": "Istanbul and Ankara are cities.", "source": "a"},
        {"chunk": "İstanbul and Ankara are cities.", "source": "b"},
    ])
    graph = build_graph(docs)
    nodes = _nodes_by_id(graph)
    assert len(nodes) == 2
    assert nodes["istanbul"]["name"] == "Istanbul"
    assert nodes["istanbul"]["mentions"] == 2
    edge = graph["edges"][0]
    assert edge["target"] == "Istanbul"
    assert edge["weight"] == 2


def test_izmir_uppercase_variants_merge():
    docs = _StubDocs([
        {"chunk": "İzmir and Turkey are places.", "source": "a"},
        {"chunk": "IZMIR and Turkey are places.", "source": "b"},
    ])
    graph = build_graph(docs)
    nodes = _nodes_by_id(graph)
    assert "izmir" in nodes
    assert nodes["izmir"]["mentions"] == 2
    assert nodes["izmir"]["sources"] == 2


def test_multiword_entity_with_dotted_i_merges():
    docs = _StubDocs([
        {"chunk": "İstanbul University is old.", "source": "a"},
        {"chunk": "Istanbul University is old.", "source": "b"},
    ])
    graph = build_graph(docs)
    nodes = _nodes_by_id(graph)
    assert "istanbul university" in nodes
    assert nodes["istanbul university"]["mentions"] == 2


def test_single_chunk_dotted_node_id_is_normalized():
    docs = _StubDocs([{"chunk": "İstanbul and Ankara.", "source": "a"}])
    graph = build_graph(docs)
    ids = {node["id"] for node in graph["nodes"]}
    assert ids == {"ankara", "istanbul"}
    assert "i\u0307stanbul" not in ids


def test_same_source_two_spellings_counts_one_source():
    docs = _StubDocs([
        {"chunk": "İstanbul and Ankara.", "source": "same"},
        {"chunk": "Istanbul and Ankara.", "source": "same"},
    ])
    graph = build_graph(docs)
    node = _nodes_by_id(graph)["istanbul"]
    assert node["mentions"] == 2
    assert node["sources"] == 1
    assert graph["edges"][0]["sources"] == 1


def test_control_english_graph_unchanged():
    docs = _StubDocs([
        {"chunk": "Ankara and Turkey.", "source": "a"},
        {"chunk": "Ankara and Turkey.", "source": "b"},
    ])
    graph = build_graph(docs)
    nodes = _nodes_by_id(graph)
    assert set(nodes) == {"ankara", "turkey"}
    assert nodes["ankara"]["mentions"] == 2
    assert len(graph["edges"]) == 1
    assert graph["edges"][0]["weight"] == 2


def test_control_codes_years_and_determinism_unchanged():
    docs = _StubDocs([
        {"chunk": "Ankara code L-7781 in 2024.", "source": "a"},
    ])
    first = build_graph(docs)
    second = build_graph(docs)
    assert first == second
    ids = {node["id"] for node in first["nodes"]}
    assert {"ankara", "l-7781", "2024"} <= ids


def test_control_min_edge_filter_and_empty_docs():
    docs = _StubDocs([
        {"chunk": "İstanbul and Ankara.", "source": "a"},
        {"chunk": "Istanbul and Ankara.", "source": "b"},
    ])
    assert build_graph(docs, min_edge=2)["stats"]["edges"] == 1
    assert build_graph(docs, min_edge=3)["stats"]["edges"] == 0
    empty = build_graph(_StubDocs([]))
    assert empty["nodes"] == []
    assert empty["edges"] == []
    assert empty["stats"]["chunks_scanned"] == 0
