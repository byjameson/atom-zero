# V2-T3 - memory summary

Add `ConversationMemory.type_totals(session_id)` to
`src/atomzero/conversation_memory.py` and `CavaAgent.memory_summary()` to
`src/atomzero/cava_agent.py`.

## Behavior

`type_totals(session_id)` returns, for each of the five record types `task`,
`constraint`, `decision`, `preference`, `fact`:

```python
{"total": <all records>, "active": <records with valid_to is None>}
```

`CavaAgent.memory_summary(session_id="default")` returns exactly:

```python
{
    "session_id": session_id,
    "totals": <memory.type_totals(session_id)>,
    "views": <memory.views(session_id)>,
    "ranked": <ranked_tasks(session_id)>,
}
```

Superseded records stay in `total` but not in `active` or the active views.
Do not change existing record transitions.

Run `python -m pytest tests/test_cava_v2_t3.py -q`.
