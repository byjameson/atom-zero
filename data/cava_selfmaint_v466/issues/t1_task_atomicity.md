# improvement._read_json deep JSON recursion

In `src/atomzero/improvement.py`, `_read_json()` calls `json.loads(raw)` unguarded; deeply nested JSON raises RecursionError out of _read_json and main() (which catches only OSError/ValueError) instead of ValueError and CLI exit code 2.

Deeply nested JSON (file/stdin) must raise ValueError and CLI exit 2 with an `error:` message and never RecursionError; valid/BOM/moderate-depth JSON, empty/malformed JSON and missing files stay unchanged.
