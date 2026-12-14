# V6-T5 - hit sources

Add `hit_sources(hits)` to `src/atomzero/doc_memory.py`.

## Behavior

- Return the sorted unique non-empty `source` strings from a list of hit
  dicts.
- Missing, `None` and non-string sources are ignored.
- An empty list returns `[]`.

Run `python -m pytest tests/test_cava_v6_t5.py -q`.
