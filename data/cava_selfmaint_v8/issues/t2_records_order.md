# V8-T2 memory record order

Repair `ConversationMemory.records(...)` in
`src/atomzero/conversation_memory.py`.

## Current defect

The query orders only by `valid_from DESC`. `valid_from` has one-second
precision, so records written in the same second tie and SQLite returns
insertion order (oldest first).

## Required behavior

- Add `rowid DESC` after `valid_from DESC`.
- Keep the type and state filters and the return shape unchanged.
- Same-second records must be newest first; different `valid_from` values must
  still order newest first.

Run `python -m pytest tests/test_cava_v8_t2.py -q`.
