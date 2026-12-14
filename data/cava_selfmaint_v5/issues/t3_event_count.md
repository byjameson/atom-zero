# V5-T3 - event count

Add `ConversationMemory.event_count(session_id)` to
`src/atomzero/conversation_memory.py`.

## Behavior

- Return the number of stored events for that session as an `int`.
- An unknown session returns `0`.
- Events from other sessions are not counted.

Run `python -m pytest tests/test_cava_v5_t3.py -q`.
