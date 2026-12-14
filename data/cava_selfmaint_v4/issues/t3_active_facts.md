# V4-T3 - active facts

Add `ConversationMemory.active_facts(session_id)` to
`src/atomzero/conversation_memory.py` and
`CavaAgent.active_facts(session_id="default")` to
`src/atomzero/cava_agent.py`.

## Behavior

- Return the `value` strings of the active `fact` records for the session,
  sorted by record `id`.
- Superseded facts are excluded.
- An unknown session returns `[]`.
- The `CavaAgent` method is a thin facade over the memory method and defaults
  to the `default` session.

Run `python -m pytest tests/test_cava_v4_t3.py -q`.
