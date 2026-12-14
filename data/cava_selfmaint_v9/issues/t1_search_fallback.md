# V9-T1 memory search fallback order

Repair `ConversationMemory.search(...)` in
`src/atomzero/conversation_memory.py`.

## Current defect

When lexical FTS returns no rows, the fallback query orders only by
`valid_from DESC`. Rows written in the same second tie and SQLite returns
insertion order.

## Required behavior

- Add `rowid DESC` after `valid_from DESC` in the fallback query.
- Keep the FTS path, hybrid path, limit and return shape unchanged.
- Same-second fallback rows must be newest first; a normal FTS hit must still
  return its match.
- The repaired body must contain `rowid DESC`; the old body does not.

Run `python -m pytest tests/test_cava_v9_t1.py -q`.
