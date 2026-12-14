# V7-T5 names by status

Add `names_by_status(registry, status)` to `src/atomzero/tool_registry.py`.

## Behavior

- Accept a `ToolRegistry` and a status string.
- Return the sorted tool `name` strings whose `status` equals the argument.
- A missing status counts as `accepted`; an unknown status returns `[]`.
- An empty registry returns `[]`.

Run `python -m pytest tests/test_cava_v7_t5.py -q`.
