# memory-ledger --list crashes on a non-object JSON line

`MemoryLedger.read` in `src/atomzero/memory_ledger.py` parses each non-empty
ledger line and appends it without checking that it is a JSON object. A line
that is valid JSON but not an object (for example `123`) is returned as-is;
`summary()` then calls `.get` on it and `atomzero-memory-ledger --list` exits
with `AttributeError: 'int' object has no attribute 'get'`.

Replace the selected `entries.append(event)` statement so a non-object line
raises `MemoryLedgerError` with the file and line number, matching how invalid
JSON is already reported. Valid events must still be returned unchanged.
