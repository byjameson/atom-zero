"""Reference patch 1: use Turkish-aware folding in knowledge_graph.graph_path."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/knowledge_graph.py"
OLD = '''    graph = build_graph(
        docs, limit_chunks=limit_chunks, min_edge=1,
        max_entities=max_entities)
    nodes = {node["name"].lower(): node for node in graph["nodes"]}
    if source.lower() not in nodes or target.lower() not in nodes:
        return {
            "found": False,
            "source": source,
            "target": target,
            "path": [],
            "edges": [],
            "reason": "entity not present in the local graph",
            "available_entities": [node["name"]
                                   for node in graph["nodes"][:12]],
            "method": "co-occurrence BFS",
        }
    if source.lower() == target.lower():
        return {
            "found": True,
            "source": source,
            "target": target,
            "path": [nodes[source.lower()]["name"]],
            "edges": [],
            "hops": 0,
            "method": "co-occurrence BFS",
        }
    adjacency = defaultdict(list)
    edge_map = {}
    for edge in graph["edges"]:
        left = edge["source"].lower()
        right = edge["target"].lower()
        adjacency[left].append(right)
        adjacency[right].append(left)
        edge_map[(left, right)] = edge
        edge_map[(right, left)] = edge
    start = source.lower()
    goal = target.lower()
'''
NEW = '''    from atomzero.morphology import turkish_lower

    graph = build_graph(
        docs, limit_chunks=limit_chunks, min_edge=1,
        max_entities=max_entities)
    nodes = {turkish_lower(node["name"]): node for node in graph["nodes"]}
    source_key = turkish_lower(source)
    target_key = turkish_lower(target)
    if source_key not in nodes or target_key not in nodes:
        return {
            "found": False,
            "source": source,
            "target": target,
            "path": [],
            "edges": [],
            "reason": "entity not present in the local graph",
            "available_entities": [node["name"]
                                   for node in graph["nodes"][:12]],
            "method": "co-occurrence BFS",
        }
    if source_key == target_key:
        return {
            "found": True,
            "source": source,
            "target": target,
            "path": [nodes[source_key]["name"]],
            "edges": [],
            "hops": 0,
            "method": "co-occurrence BFS",
        }
    adjacency = defaultdict(list)
    edge_map = {}
    for edge in graph["edges"]:
        left = turkish_lower(edge["source"])
        right = turkish_lower(edge["target"])
        adjacency[left].append(right)
        adjacency[right].append(left)
        edge_map[(left, right)] = edge
        edge_map[(right, left)] = edge
    start = source_key
    goal = target_key
'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    path = Path(args.repo) / TARGET
    raw = path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    count = text.count(OLD)
    if count != 1:
        raise SystemExit(f"anchor occurs {count} times in {path}, expected 1")
    out = text.replace(OLD, NEW, 1)
    if newline != "\n":
        out = out.replace("\n", newline)
    path.write_bytes(out.encode("utf-8"))
    applied = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    if applied.count(NEW) != 1 or applied.count(OLD) != 0:
        raise SystemExit(f"verification failed for {path}")
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
