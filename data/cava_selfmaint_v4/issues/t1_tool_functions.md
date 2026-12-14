# V4-T1 - tool functions

Add `tool_functions(tools=None)` to `src/atomzero/accepted_tools.py`.

## Behavior

- `tools` is an optional mapping as returned by `load_tools()`; when it is
  `None`, use the packaged registry.
- Return the sorted list of function names (plain strings) in the selection.
- The packaged registry has eight functions; `tool_functions({})` returns `[]`.
- Do not load or execute the tool code again when a mapping is provided.

Run `python -m pytest tests/test_cava_v4_t1.py -q`.
