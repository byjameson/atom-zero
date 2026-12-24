# adapter_candidates._load_json deep JSON recursion

In `src/atomzero/adapter_candidates.py`, `_load_json()` calls `json.loads(raw)` unguarded; deeply nested candidate/gate JSON raises RecursionError out of _load_json and the CLI instead of ValueError / exit 2.

Deeply nested JSON (file/stdin) must raise ValueError and never RecursionError; valid/BOM/moderate JSON, non-object JSON, malformed JSON and missing files stay unchanged.
