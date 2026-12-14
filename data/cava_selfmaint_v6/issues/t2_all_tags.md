# V6-T2 - all tags

Add `ConversationMemory.all_tags(session_id)` to
`src/atomzero/conversation_memory.py`.

## Behavior

- Read every record for the session with `self.records(session_id)`.
- Each record's `tags` column is a JSON-encoded list string.
- Return the sorted unique tag strings across all records.
- An unknown session returns `[]`; other sessions are not included.
- Contract: the body must call `json.loads`.

Run `python -m pytest tests/test_cava_v6_t2.py -q`.
