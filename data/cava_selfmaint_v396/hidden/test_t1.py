"""Hidden tests for knowledge_graph.graph_path Turkish dotted-I identity.

Defect: build_graph() stores node ids with Turkish-aware turkish_lower(), so
the node for "İstanbul" has id "istanbul". graph_path() instead folds node
names, edges and query strings with plain str.lower(), which turns "İstanbul"
into "i\u0307stanbul". Querying the graph by the documented node id or by an
ASCII "Istanbul" spelling therefore fails to find an existing entity and its
paths.
"""
from __future__ import annotations

import json

from atomzero.knowledge_graph import build_graph, graph_path


class _Docs:
    def __init__(self, chunks):
        self._chunks = [dict(item) for item in chunks]

    def chunks(self, limit=500):
        return [dict(item) for item in self._chunks[:limit]]


def _geo_docs():
    return _Docs([{
        "source": "geo.txt",
        "title": "Geo",
        "page": None,
        "section": "",
        "chunk": "İstanbul is a city. Ankara is a city.",
    }])


def _chain_docs():
    return _Docs([
        {"source": "chain1.txt", "title": "Chain 1", "page": None,
         "section": "", "chunk": "İstanbul is in Turkey."},
        {"source": "chain2.txt", "title": "Chain 2", "page": None,
         "section": "", "chunk": "Turkey uses the launch code L-7781."},
    ])


def _ascii_docs():
    return _Docs([
        {"source": "chain1.txt", "title": "Chain 1", "page": None,
         "section": "", "chunk": "Ankara is in Turkey."},
        {"source": "chain2.txt", "title": "Chain 2", "page": None,
         "section": "", "chunk": "Turkey uses the launch code L-7781."},
    ])


def test_graph_node_id_is_turkish_lowered_istanbul():
    graph = build_graph(_geo_docs())
    ids = [node["id"] for node in graph["nodes"]]
    assert "istanbul" in ids
    assert "i\u0307stanbul" not in ids


def test_graph_path_accepts_node_id_istanbul_to_ankara():
    result = graph_path(_geo_docs(), "istanbul", "ankara")
    assert result["found"] is True
    assert result["source"] == "İstanbul"
    assert result["target"] == "Ankara"
    assert result["path"] == ["İstanbul", "Ankara"]
    assert result["hops"] == 1


def test_graph_path_accepts_ascii_capital_i_spelling():
    result = graph_path(_geo_docs(), "Istanbul", "ankara")
    assert result["found"] is True
    assert result["path"] == ["İstanbul", "Ankara"]


def test_graph_path_accepts_turkish_node_id_as_target():
    result = graph_path(_geo_docs(), "ankara", "istanbul")
    assert result["found"] is True
    assert result["source"] == "Ankara"
    assert result["target"] == "İstanbul"
    assert result["path"] == ["Ankara", "İstanbul"]


def test_graph_path_same_entity_shortcut_accepts_node_id():
    result = graph_path(_geo_docs(), "istanbul", "istanbul")
    assert result["found"] is True
    assert result["path"] == ["İstanbul"]
    assert result["hops"] == 0
    assert result["edges"] == []


def test_graph_path_same_entity_shortcut_folds_dotted_and_ascii_i():
    result = graph_path(_geo_docs(), "Istanbul", "İstanbul")
    assert result["found"] is True
    assert result["path"] == ["İstanbul"]
    assert result["hops"] == 0


def test_graph_path_multihop_from_istanbul_node_id():
    result = graph_path(_chain_docs(), "istanbul", "L-7781", max_depth=3)
    assert result["found"] is True
    assert result["path"] == ["İstanbul", "Turkey", "L-7781"]
    assert result["hops"] == 2
    assert len(result["edges"]) == 2


def test_graph_path_trims_whitespace_around_istanbul_query():
    result = graph_path(_geo_docs(), "  istanbul  ", " ankara ")
    assert result["found"] is True
    assert result["path"] == ["İstanbul", "Ankara"]


def test_graph_path_dotted_spelling_control_still_works():
    result = graph_path(_geo_docs(), "İstanbul", "ankara")
    assert result["found"] is True
    assert result["path"] == ["İstanbul", "Ankara"]


def test_graph_path_ascii_control_path_still_works():
    result = graph_path(_ascii_docs(), "ankara", "l-7781", max_depth=3)
    assert result["found"] is True
    assert result["path"] == ["Ankara", "Turkey", "L-7781"]


def test_graph_path_missing_entity_control_remains_not_found():
    result = graph_path(_geo_docs(), "istanbul", "Ghost")
    assert result["found"] is False
    assert result["reason"] == "entity not present in the local graph"
    assert "Ankara" in result["available_entities"]
    assert "İstanbul" in result["available_entities"]
    assert json.loads(json.dumps(result))["found"] is False
