# MemoryLedger.append persists raw non-mapping content payloads

In `src/atomzero/memory_ledger.py`, `MemoryLedger.append(..., before="private secret text")`, `after`, `meta`, list/tuple/int payloads are accepted and written to the JSONL ledger; `verify()` still returns ok=True, bypassing the content-free ledger contract.

`MemoryLedger.append` must validate `before`, `after` and `meta` are mappings (or None) after the content-key check and before creating/writing the ledger file, raising MemoryLedgerError, preserving valid behavior.
