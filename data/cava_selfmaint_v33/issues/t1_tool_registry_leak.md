# V33-T1 ToolRegistry leaks its internal entries

Repair two `return` statements in `src/atomzero/tool_registry.py` using two
region edits:

1. `ToolRegistry.list` — `find:return [{key: value`
2. `ToolRegistry.get` — `find:return item`

## Current defect

`list()` builds fresh outer dicts but passes the nested `triggers` list,
`tests` dict and `provenance` dict by reference. `get()` returns the internal
entry dict directly. A caller who mutates a returned entry changes the
registry (`self.tools`).

## Required behavior

- `list()` returns entries whose nested values are independent copies; the
  `path` key stays excluded; every other field (`name`, `version`,
  `description`, `code`, `code_sha256`, `triggers`, `tests`, `provenance`,
  `status`) keeps its value.
- `get(name)` returns an independent copy of the entry; `None` for a missing
  name stays unchanged.
- Reads never mutate the registry; `self.tools` keeps its original contents
  after callers mutate returned values.
- `save()` behavior and validation stay unchanged.
- Replace only the two `return` statements; keep method signatures and the
  `path` exclusion. Do not change other methods.

Run `python -m pytest tests/test_cava_v33_t1.py -q`.
