# V3-T1 - tool versions

Add `tool_versions(tools=None)` to `src/atomzero/accepted_tools.py`.

## Behavior

- `tools` is an optional mapping as returned by `load_tools()`; when it is
  `None`, use the packaged registry.
- Return a dict mapping each `int` version to the number of selected tools with
  that version, in ascending version order.
- Filter by the functions present in `tools` when a mapping is provided.
- `tool_versions({})` returns `{}`.

Run `python -m pytest tests/test_cava_v3_t1.py -q`.
