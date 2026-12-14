# V7-T6 event texts

Add `ConversationMemory.event_texts(session_id)` to
`src/atomzero/conversation_memory.py`.

## Behavior

- Return the event texts in insertion order (the event table's `rowid`).
- Other sessions are excluded.
- An unknown session returns `[]`.

Run `python -m pytest tests/test_cava_v7_t6.py -q`.
