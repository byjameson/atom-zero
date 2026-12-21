# accepted_tools.load_tools mishandles malformed tools payloads

In `src/atomzero/accepted_tools.py`, `load_tools` iterates
`payload.get("tools", [])` without validating the container/entries: string,
null, mapping or non-object entries crash with AttributeError/TypeError or
silently return an empty registry for `{"tools": {}}`.

`accepted_tools.load_tools` must reject a malformed `tools` container that is
not a list and any non-object `tools` entry with `AcceptedToolError`, while
preserving valid tool loading/execution/routing, duplicate rejection, hash and
required-field validation, and non-object top-level payload rejection.
