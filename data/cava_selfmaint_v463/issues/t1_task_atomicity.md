# drift.load_profile deep JSON recursion

In `src/atomzero/drift.py`, `load_profile()` calls `json.loads` unguarded; deeply nested profile JSON raises RecursionError out of load_profile and main() (which catches only OSError/ValueError/JSONDecodeError) instead of ValueError and CLI exit code 2.

Deeply nested profile JSON must raise ValueError (so CLI main() returns 2 with an `input error:` message) and never RecursionError; valid/BOM/moderate-depth profiles, non-object or malformed JSON and missing files stay unchanged.
