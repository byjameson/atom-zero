# T3 - Cava memory snapshot

Add `ConversationMemory.counts(session_id)` in
`src/atomzero/conversation_memory.py` and `CavaAgent.snapshot()` in
`src/atomzero/cava_agent.py`.

## Behavior

`counts(session_id)` returns, for each of the five record types `task`,
`constraint`, `decision`, `preference`, `fact`:

```python
{"total": <all records of that type>, "active": <records with valid_to is None>}
```

`CavaAgent.snapshot(session_id="default")` returns exactly:

```python
{
    "session_id": session_id,
    "counts": <memory.counts(session_id)>,
    "views": <memory.views(session_id)>,
    "ranked": <ranked_tasks(session_id)>,
}
```

Superseded records stay in `total` but are absent from `active` and from the
active `views` lists. Do not change existing record transitions.

Run `python -m pytest tests/test_cava_t3.py -q`.
