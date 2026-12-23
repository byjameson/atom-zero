# knowledge_graph.build_graph Turkish dotted-I entity split

In `src/atomzero/knowledge_graph.py`, `build_graph` uses plain `.lower()`, which turns `İ` into `i` plus a combining dot. The same entity appearing as `İstanbul` and `Istanbul` across chunks becomes two nodes and two edges of weight 1; `min_edge=2` then drops the edge entirely.

Normalize every node key, edge key, sort key, allowed-set value and node id in `build_graph` with `turkish_lower` from `atomzero.morphology`.
