# V2-T1 - tool manifest

Add `tool_manifest(tools=None)` to `src/atomzero/accepted_tools.py`.

## Behavior

- `tools` is an optional mapping as returned by `load_tools()`; when it is
  `None`, use the packaged registry.
- Return a list of dictionaries sorted by `name`, each with exactly:
  `name` (str), `version` (int).
- Filter by the functions present in `tools` when a mapping is provided.
- `tool_manifest({})` returns `[]`.
- Do not change the registry JSON or remove existing behavior.

Run `python -m pytest tests/test_cava_v2_t1.py -q`.
