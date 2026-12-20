# lexical ConversationMemory.search returns unrelated recent records when the query matches nothing

In `src/atomzero/conversation_memory.py`, `ConversationMemory.search` catches
`sqlite3.OperationalError` from the FTS5 query by setting `rows = []`, and the
later `elif not rows:` branch (lines 477-481) then assumes the FTS index
failed and selects the newest records from the session. As a result a working
lexical FTS query with zero matches returns unrelated recent records, and
`context(session_id, query)` places them under `RELEVANT` even though the query
term does not occur in them.

Track whether the FTS query raised `sqlite3.OperationalError` and use the
latest-records fallback only in that failure case, so lexical search returns
`[]` when an operational FTS query has no matches. Keep matching lexical
results, hybrid/neural reranking, empty-query handling, and fallback when the
FTS table itself raises `OperationalError` unchanged.
