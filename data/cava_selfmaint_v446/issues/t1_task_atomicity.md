# reliability.load_jsonl deep JSON recursion

In `src/atomzero/reliability.py`, `load_jsonl()` catches `(json.JSONDecodeError, ValueError)` around `json.loads`; deeply nested JSON raises RecursionError, escaping load_jsonl/main() instead of ValueError('... invalid JSON ...') / exit code 2.

Deeply nested JSON lines must raise ValueError mentioning invalid JSON and the line number (CLI exits 2); malformed JSON, duplicate keys, BOM/valid lines, missing files and non-object entries stay unchanged.
