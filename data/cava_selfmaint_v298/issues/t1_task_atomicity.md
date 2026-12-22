# chat_server GET /v1/learning/adapters crashes on malformed active_adapter.json

In `src/atomzero/chat_server.py`, `Handler.do_GET` parses `active_adapter_file` with `json.loads(...).get("path", "")` inside an `except (OSError, json.JSONDecodeError)` block; valid non-object JSON (list/null/number/string/bool) raises `AttributeError` out of GET, non-string paths are stringified, and non-UTF-8 bytes leak `UnicodeDecodeError`.

`Handler.do_GET` must parse active adapter JSON into a variable, catch `(OSError, UnicodeDecodeError, json.JSONDecodeError)`, require a dict payload and a string `path`, otherwise set `active = ""`, preserving valid active paths and history entries.
