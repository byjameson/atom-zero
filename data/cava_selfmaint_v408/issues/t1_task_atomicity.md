# doc_memory.extractive_summary non-finite max_sentences

In `src/atomzero/doc_memory.py`, `extractive_summary()` converts `max_sentences` with `int(max_sentences)` inside `except (TypeError, ValueError)`. A non-finite float (`inf`/`-inf`) raises OverflowError instead of falling back to the default 5 used for other invalid values.

Non-finite `max_sentences` (inf/-inf) must fall back to the default 5 (clamped 1..20) like TypeError/ValueError; valid ints/coercions, dedup, truncation and empty-chunk behavior stay unchanged.
