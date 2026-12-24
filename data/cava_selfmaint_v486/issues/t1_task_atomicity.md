# chat_human._task_label malformed tags guard

In `src/atomzero/chat_human.py`, `_task_label()` catches only ValueError around `_normalize_tags`: non-iterable tags raise TypeError, dict tags leak keys and bytes/bytearray tags iterate integer byte values into the label.

Malformed tags (non-iterable/bool/object/dict/bytes/bytearray) must yield plain labels with no tags suffix; valid list/comma string/None/empty tags, invalid-element fallback, due/priority formatting and other fields stay unchanged.
