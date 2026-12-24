# claims._hit_context None/0/False metadata coercion

In `src/atomzero/claims.py`, `_hit_context()` uses `str(hit.get(key, ''))`, so explicit None/0/False metadata become literal 'None'/'0'/'False' in evidence context; claims containing 'none'/'false' then get false weak support/evidence from hits with no term overlap.

None/0/False title/section/chunk must contribute empty strings; valid metadata joining, link_evidence supported/weak/unsupported behavior and non-string/blank chunk skipping stay unchanged.
