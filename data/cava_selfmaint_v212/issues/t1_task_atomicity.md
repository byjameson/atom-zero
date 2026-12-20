# knowledge_gaps._clean_query silently coerces non-string queries

In `src/atomzero/knowledge_gaps.py`, `_clean_query` computes
`str(query or "")`, so truthy non-string queries (ints, floats, booleans,
lists, dicts, tuples) are silently coerced and stored instead of rejected.

`_clean_query` must reject non-string queries (null, ints, floats, bools,
lists, dicts, tuples) with `KnowledgeGapError` while preserving whitespace
normalization, length/NUL checks, valid strings, and dedupe/counting.
