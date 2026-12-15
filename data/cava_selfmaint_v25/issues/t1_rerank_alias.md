# V25-T1 rerank_hits returns aliased input dicts when the query has no terms

Repair the `if not terms or not hits: return hits[:k]` statement (top-level
statement 2) of `rerank_hits(...)` in `src/atomzero/doc_memory.py` with a
region edit.

## Current defect

When the query yields no content terms (for example `"the of"`), the early
return returns `hits[:k]` directly. The returned dictionaries are the caller's
input dictionaries, so mutating a result item also mutates the caller's `hits`
list.

## Required behavior

- With a query that has no content terms, the function returns independent
  dict copies (up to `k`) preserving the original hit fields and order.
- Mutating `result[0]["title"]` or another field must not change the caller's
  `hits[0]`.
- Empty `hits`, `k=0`, and the normal scored/reranked path keep their current
  behavior and return values.
- Do not mutate the input `hits` list or its dicts in any path.
- Replace only the selected `if` statement region; keep the function
  signature and return shape. Do not change other functions.

Run `python -m pytest tests/test_cava_v25_t1.py -q`.
