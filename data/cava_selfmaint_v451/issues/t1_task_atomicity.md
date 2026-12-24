# self_code_diff._load deep JSON recursion

In `src/atomzero/self_code_diff.py`, `_load()` catches only `(OSError, json.JSONDecodeError)` around `json.loads`; deeply nested JSON raises `RecursionError`, escaping `_load()`/`main()` instead of `ValueError('could not read ...')` / exit code 2, and invalid UTF-8 / JSON oversized-int ValueError bypass the wrapper.

Deep JSON recursion, invalid UTF-8 and JSON int-limit ValueError must raise `ValueError('could not read ...')` so CLI exits 2; malformed JSON, shallow array-root rejection, valid reports, stdin loading and compare exit codes stay unchanged.
