# memory-ledger --verify crashes on a non-object JSON line

`MemoryLedger.verify` in `src/atomzero/memory_ledger.py` assumes every
non-empty line of the ledger is a JSON object. A line that is valid JSON but
not an object (for example `123` or `null`) reaches
`REQUIRED_KEYS - set(event)` and raises
`TypeError: 'int' object is not iterable` instead of reporting the corruption.
`atomzero-memory-ledger --verify` therefore exits with a traceback.

Replace the selected `missing = ...` statement so a non-object line is recorded
as a verification error with its line number and the scan continues; valid
events must still be checked exactly as before.
