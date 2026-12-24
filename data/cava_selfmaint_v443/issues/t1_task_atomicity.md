# cava_agent.CavaAgent.memory_answer non-string text

In `src/atomzero/cava_agent.py`, `memory_answer()` guards only with `_looks_like_memory_query(text)` which coerces via `str(...)`; a non-string value that looks query-like passes and `pattern.search(text)` then raises TypeError on the original object instead of returning None.

`memory_answer()` must return None for non-string text (int, float, list, dict, bytes, bool) without raising; None/empty strings, valid string state queries, imperative turns, status/summary replies and str subclasses stay unchanged.
