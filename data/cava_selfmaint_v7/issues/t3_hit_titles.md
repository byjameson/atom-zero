# V7-T3 hit titles

Add `hit_titles(hits)` to `src/atomzero/doc_memory.py`.

## Behavior

- Return the sorted unique non-empty `title` strings from a list of hit dicts.
- Missing, `None` and non-string titles are ignored.
- An empty list returns `[]`.

Run `python -m pytest tests/test_cava_v7_t3.py -q`.
