# chat_server.resolve_adapter mishandles malformed active-adapter metadata

In `src/atomzero/chat_server.py`, `resolve_adapter` catches only OSError/JSONDecodeError and calls `payload.get`; invalid UTF-8 leaks ValueError, JSON null/list/scalar raises AttributeError, and non-string path is stringified.

`resolve_adapter("auto", active_file)` must treat a missing/unreadable/non-UTF-8/invalid-JSON/non-object active-adapter file and a missing/null/non-string `path` as no adapter and return `""`, while returning explicit adapter names unchanged and valid string paths verbatim.
