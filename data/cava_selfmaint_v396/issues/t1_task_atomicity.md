# knowledge_graph.graph_path Turkish dotted-I identity

In `src/atomzero/knowledge_graph.py`, `build_graph()` stores node ids with `turkish_lower()` (`"İstanbul"` -> `"istanbul"`), but `graph_path()` folds node names, query strings and edge endpoints with plain `str.lower()` (`"İstanbul"` -> `"i\u0307stanbul"`). Querying by the documented node id or ASCII spelling fails to find an existing entity and its paths.

Use `atomzero.morphology.turkish_lower` for node keys, source/target keys, edge endpoints and BFS start/goal in `graph_path()`.
