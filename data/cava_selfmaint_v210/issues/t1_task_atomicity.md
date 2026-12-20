# doc_memory.diverse_hits returns one hit for limit <= 0

In `src/atomzero/doc_memory.py`, `diverse_hits` appends the first hit to
`selected` before checking `if len(selected) >= limit: break`. With `limit=0`
or any negative limit, `1 >= 0` is immediately true, so it returns one hit
instead of an empty list.

`diverse_hits` must return `[]` when `limit <= 0` while preserving
positive-limit source diversity, duplicate-chunk suppression, `per_source`
caps, ordering, and empty-input behavior.
