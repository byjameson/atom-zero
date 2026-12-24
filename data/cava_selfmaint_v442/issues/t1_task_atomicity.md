# escalation._read_json deep JSON recursion

In `src/atomzero/escalation.py`, `_read_json()` catches only `json.JSONDecodeError`; a valid but deeply nested JSON document raises `RecursionError`, escaping `_read_json()` and `main()` (which catches only OSError/ValueError) instead of returning exit code 2.

Deeply nested JSON from files or stdin must raise `ValueError('invalid JSON ...')` so CLI returns 2; ordinary malformed JSON, empty input, BOM, valid JSON, stdin-once rule and valid CLI decisions stay unchanged.
