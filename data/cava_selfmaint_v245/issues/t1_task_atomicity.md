# trend._load_ledger splits on Unicode line separators

In `src/atomzero/trend.py`, `_load_ledger` uses `splitlines()`, which splits
records on U+2028, U+2029 and U+0085 inside legal JSON string values, breaking
one JSONL record into malformed fragments and raising `ValueError: invalid
JSON`.

`trend._load_ledger` must split records only on actual newline characters so
valid Unicode line-separator characters inside JSON strings load unchanged,
while preserving blank-line skipping, CRLF, BOM, missing-file and invalid-entry
behavior.
