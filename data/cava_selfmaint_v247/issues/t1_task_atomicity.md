# jepa_rerank.rerank shallow-copies hits and aliases nested metadata

In `src/atomzero/jepa_rerank.py`, `JEPAReranker.rerank` builds `item =
dict(hits[index])`, shallow-copying caller hits. Nested metadata lists/dicts
stay shared, so mutating returned hit metadata modifies the caller's input
hits.

`JEPAReranker.rerank` must return independent deep copies of hits so mutating
nested metadata/lists in returned hits cannot modify caller input, while
preserving ordering, tie order, scores, `k` and lexical blend.
