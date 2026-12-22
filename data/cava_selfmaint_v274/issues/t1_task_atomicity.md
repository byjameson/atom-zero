# chat_server.Handler._improvement_ledger splits JSONL on Unicode separators

In `src/atomzero/chat_server.py`, `Handler._improvement_ledger` reads JSONL with `splitlines()`, splitting valid JSON strings/keys containing U+2028/U+2029/U+0085 and raising JSONDecodeError.

`Handler._improvement_ledger` must split JSONL only on actual LF newlines so valid records with Unicode line separators parse intact, while preserving normal/CRLF/blank-line/missing/malformed-file behavior.
