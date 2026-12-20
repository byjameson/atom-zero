# conversation_memory.add_record merge drops the new value

In `ConversationMemory.add_record` (`src/atomzero/conversation_memory.py`),
when an active record already exists for the same `(session_id, type, key)`,
the merge path updates `evidence`, `confidence` and `tags` but never stores
the incoming `value`. The FTS row is only refreshed when a tag was added and
is rebuilt from `existing["value"]`, so both `records.value` and
`records_fts.value` keep the old text. `add_turn` derives the key from the
first 8 normalized tokens, so two distinct constraints sharing that prefix
collide and the newer value is silently lost from records, FTS search and
context.

Replace the merge update block so the incoming `value` is persisted and the
FTS row is refreshed when the value changed (as well as when a new tag was
added), while preserving the existing evidence, confidence and tag merging
and returning the existing record id.
