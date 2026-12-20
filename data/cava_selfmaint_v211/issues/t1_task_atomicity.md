# MemoryLedger.read returns one event for limit <= 0

In `src/atomzero/memory_ledger.py`, `MemoryLedger.read` ends with
`return entries[-max(1, int(limit)):][::-1]`. The `max(1, ...)` clamp maps
`limit=0` and every negative limit to 1, so `read(limit=0)` still returns the
newest ledger event instead of an empty list.

`MemoryLedger.read` must return `[]` for `limit <= 0` (including with `op`/
`scope` filters) while preserving newest-first ordering, positive/default
limits, filtering, and malformed-line validation.
