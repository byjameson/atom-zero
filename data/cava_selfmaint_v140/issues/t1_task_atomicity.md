# load_tools crashes with AttributeError on a JSON list

`load_tools` in `src/atomzero/accepted_tools.py` parses the registry JSON and
immediately calls `payload.get("tools", [])`. When the file is valid JSON but
not an object (for example `[]` or `"x"`), this raises
`AttributeError: 'list' object has no attribute 'get'` instead of the
module's own `AcceptedToolError`. A malformed user-supplied registry therefore
surfaces as an internal traceback.

Replace the selected `tools = {}` statement so a non-object payload raises
`AcceptedToolError` with the file path, while a valid object keeps loading
tools exactly as before.
