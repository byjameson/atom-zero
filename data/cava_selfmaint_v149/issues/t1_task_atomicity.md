# add_record consumes a tags iterable twice

`ConversationMemory.add_record` in `src/atomzero/conversation_memory.py`
serializes `tags` with `json.dumps(list(tags))` for the record row and then
passes the same object to `_fts_insert`, which joins it again. For a generator
or any other one-shot iterable the second use is empty, so the record stores
its tags but the full-text index has none of them: `search` cannot find the
record by its tags.

Replace the selected `record_id = ...` statement so the tags iterable is
materialized once before both uses. List tags and the stored JSON must stay
unchanged.
