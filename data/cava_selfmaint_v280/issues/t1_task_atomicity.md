# doc_memory.DocMemory.integrity leaves an open write transaction/lock

In `src/atomzero/doc_memory.py`, The FTS5 `INSERT INTO docs(docs) VALUES('integrity-check')` statement starts a write transaction that `integrity()` never commits or rolls back, so a clean check leaves `in_transaction=True` and holds a write lock that blocks other connections.

`DocMemory.integrity` must leave the connection's transaction state unchanged after its FTS5 integrity check (using a savepoint/rollback that preserves any caller-owned outer transaction), so a clean check leaves `in_transaction` false and does not block an independent writer, while still reporting orphan rows and FTS errors and keeping index row counts unchanged.
