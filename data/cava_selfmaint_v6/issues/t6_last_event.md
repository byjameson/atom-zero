# V6-T6 - last event text

Add `ConversationMemory.last_event_text(session_id)` to
`src/atomzero/conversation_memory.py`.

## Behavior

- Return the text of the most recently inserted event for the session.
- Use insertion order (the event table's `rowid`) so two events in the same
  second are ordered correctly.
- Return `None` when the session has no event; other sessions are not
  included.

Run `python -m pytest tests/test_cava_v6_t6.py -q`.
