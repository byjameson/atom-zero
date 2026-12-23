"""Reference patch 4: use Turkish-aware lowercase in knowledge_graph.build_graph."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/knowledge_graph.py"
OLD = '''    for item in chunks:
        entities = sorted(extract_entities(item.get("chunk", "")))[:12]
        if not entities:
            continue
        for name in entities:
            key = name.lower()
            node = nodes.setdefault(
                key, {"name": name, "mentions": 0, "sources": set()})
            node["mentions"] += 1
            node["sources"].add(item.get("source", ""))
        ordered = sorted(entities, key=lambda value: value.lower())
        for left, right in combinations(ordered, 2):
            key = (left.lower(), right.lower())
            edge = edges.setdefault(
                key, {"source": left, "target": right, "weight": 0,
                      "sources": set()})
            edge["weight"] += 1
            edge["sources"].add(item.get("source", ""))

    top_nodes = sorted(
        nodes.values(), key=lambda node: (-node["mentions"],
                                          node["name"].lower()))[:max_entities]
    allowed = {node["name"].lower() for node in top_nodes}
    top_edges = [
        edge for edge in edges.values()
        if edge["weight"] >= min_edge
        and edge["source"].lower() in allowed
        and edge["target"].lower() in allowed]
    top_edges.sort(key=lambda edge: (-edge["weight"],
                                     edge["source"].lower(),
                                     edge["target"].lower()))
    return {
        "nodes": [{
            "id": node["name"].lower(),
'''
NEW = '''    from atomzero.morphology import turkish_lower

    for item in chunks:
        entities = sorted(extract_entities(item.get("chunk", "")))[:12]
        if not entities:
            continue
        for name in entities:
            key = turkish_lower(name)
            node = nodes.setdefault(
                key, {"name": name, "mentions": 0, "sources": set()})
            node["mentions"] += 1
            node["sources"].add(item.get("source", ""))
        ordered = sorted(entities, key=turkish_lower)
        for left, right in combinations(ordered, 2):
            key = (turkish_lower(left), turkish_lower(right))
            edge = edges.setdefault(
                key, {"source": left, "target": right, "weight": 0,
                      "sources": set()})
            edge["weight"] += 1
            edge["sources"].add(item.get("source", ""))

    top_nodes = sorted(
        nodes.values(), key=lambda node: (
            -node["mentions"], turkish_lower(node["name"])))[:max_entities]
    allowed = {turkish_lower(node["name"]) for node in top_nodes}
    top_edges = [
        edge for edge in edges.values()
        if edge["weight"] >= min_edge
        and turkish_lower(edge["source"]) in allowed
        and turkish_lower(edge["target"]) in allowed]
    top_edges.sort(key=lambda edge: (-edge["weight"],
                                     turkish_lower(edge["source"]),
                                     turkish_lower(edge["target"])))
    return {
        "nodes": [{
            "id": turkish_lower(node["name"]),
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
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
