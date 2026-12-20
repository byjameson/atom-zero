# hf_backend.normalize_messages iterates top-level single messages

In `src/atomzero/hf_backend.py`, `normalize_messages` iterates `messages`
directly. A top-level string becomes one message per character, a top-level
message dict iterates its `"role"`/`"content"` keys into two messages, and a
top-level `(role, content)` pair splits into two messages; content-parts lists
in a top-level dict are never processed.

`normalize_messages` must treat a top-level string, message dict or
`(role, content)` pair as one message instead of iterating its characters,
keys or tuple elements, while preserving list-based normalization and empty
input handling.
