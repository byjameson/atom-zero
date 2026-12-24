# improvement._payload_from_args deep JSON stdin

In `src/atomzero/improvement.py`, `_payload_from_args()` calls `json.loads(raw)` for bare stdin JSON without guarding deep nesting; RecursionError escapes and `main([])` crashes with a traceback instead of returning the documented error code.

Deeply nested JSON on stdin (bare payload and JSON-typed flags) must convert RecursionError into a ValueError naming the stdin source so `main([])` returns 2 without traceback; malformed JSON messages, non-object payloads, valid stdin JSON and file inputs stay unchanged.
