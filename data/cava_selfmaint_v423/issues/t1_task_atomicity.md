# audit.summarize_results error+ok contradiction

In `src/atomzero/audit.py`, `summarize_results()` counts any result with `ok is True` as passed even when the result also has an `error` key, returning contradictory summaries (`errors: 1, passed: 1, failed: 0, ok: True`).

Any result carrying an `error` key must not count as passed and must be counted as failed; normal passed/failed/error counts, empty-input behavior and `ok` derivation stay unchanged.
