# V3-T3 - pending constraints

Add `ConversationMemory.pending_constraints(session_id)` to
`src/atomzero/conversation_memory.py` and
`CavaAgent.pending_constraints(session_id="default")` to
`src/atomzero/cava_agent.py`.

## Behavior

- Return the `value` strings of active constraints only, sorted by record `id`.
- Superseded constraints are excluded.
- `CavaAgent.pending_constraints()` delegates to memory for the session.
- Do not change existing record transitions.

Run `python -m pytest tests/test_cava_v3_t3.py -q`.
