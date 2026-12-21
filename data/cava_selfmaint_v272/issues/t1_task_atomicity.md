# knowledge_graph._clamp leaks OverflowError on non-finite bounds

In `src/atomzero/knowledge_graph.py`, `_clamp` catches (TypeError, ValueError) but `int(float("inf"))` raises OverflowError, escaping `build_graph` bounds instead of defaults.

`_clamp`/`build_graph` must treat non-finite float bounds like other invalid numeric bounds and fall back to defaults (`limit_chunks=500`, `min_edge=1`, `max_entities=80`) instead of leaking OverflowError, while clamping finite bounds and preserving graph construction.
