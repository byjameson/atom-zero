# MemoryLedger.read crashes on non-object ledger entries when filters are supplied

In `src/atomzero/memory_ledger.py`, `MemoryLedger.read` checks `op` and
`scope` filters via `event.get(...)` before validating that the parsed JSON
line is a dict. For valid JSON non-object ledger lines (`[1, 2]`, `"text"`,
`123`, `null`), `read()` without filters reaches the type check and raises
`MemoryLedgerError(... ledger entry must be a JSON object)`, but
`read(op="add")` or `read(scope="document")` calls `.get` on the non-dict and
raises an uncaught `AttributeError`.

Validate that every parsed ledger line is a JSON object before applying the
`op`/`scope` filters, raising `MemoryLedgerError` with the line number for
any non-object entry regardless of filters, while preserving valid filtered
reads and existing malformed-JSON handling.
