# V7-T2 superseded values

Add `ConversationMemory.superseded_values(session_id)` to
`src/atomzero/conversation_memory.py`.

## Behavior

- Return the `value` strings of records whose state is exactly `superseded`,
  sorted by record `id`.
- Active records and other sessions are excluded.
- An unknown session returns `[]`.

Run `python -m pytest tests/test_cava_v7_t2.py -q`.
