# V6-T4 - status counts

Add `status_counts(registry)` to `src/atomzero/tool_registry.py`.

## Behavior

- Accept a `ToolRegistry` and count its `tools` by `status`.
- Return a dict with exactly the keys `accepted` and `rejected`, including
  zeros.
- A missing status counts as `accepted`; an unknown status is ignored.
- An empty registry returns `{"accepted": 0, "rejected": 0}`.

Run `python -m pytest tests/test_cava_v6_t4.py -q`.
