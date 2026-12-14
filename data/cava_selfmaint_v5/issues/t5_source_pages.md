# V5-T5 - source pages

Add `source_pages(hits)` to `src/atomzero/doc_memory.py`.

## Behavior

- Accept a list of hit dicts.
- Return the sorted unique integer `page` values.
- Missing, `None`, boolean and non-integer pages are ignored.
- An empty list returns `[]`.

Run `python -m pytest tests/test_cava_v5_t5.py -q`.
