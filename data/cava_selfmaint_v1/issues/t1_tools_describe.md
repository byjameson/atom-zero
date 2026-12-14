# T1 - tool registry description

Add a `describe_tools(tools=None)` function to
`src/atomzero/accepted_tools.py`.

## Behavior

- `tools` is an optional mapping as returned by `load_tools()`; when it is
  `None`, use the packaged registry.
- Return a list of dictionaries, one per selected tool, sorted by `name`.
- Each dictionary has exactly these keys:
  - `name` (str)
  - `function` (str)
  - `version` (int)
  - `code_sha256` (str)
- `code_sha256` is the SHA-256 of the tool's source `code` field, equal to
  `atomzero.tool_registry.code_sha256(code)` for the registry entry.
- Filter by the functions present in `tools` when a mapping is provided.
- `describe_tools({})` returns `[]`.
- Do not change the registry JSON or remove existing behavior.

Run `python -m pytest tests/test_cava_t1.py -q`.
