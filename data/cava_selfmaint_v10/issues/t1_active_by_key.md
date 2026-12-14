# V10-T1 active-by-key tie order

Repair `ConversationMemory._active_by_key(...)` in
`src/atomzero/conversation_memory.py`.

## Current defect

The query orders only by `valid_from DESC`. When two active records for the
same session/type/key were written in the same second, SQLite resolves the tie
by insertion order (oldest first), so `_active_by_key` and `add_record` pick
the older record.

## Required behavior

- Add `rowid DESC` after `valid_from DESC` in the lookup query.
- Same-second duplicate active records must resolve to the newest row.
- `add_record` with an existing duplicate key must update and return the
  newest row's id.
- Keep the existing filters and return shape.
- The repaired body must contain `rowid DESC`; the old body does not.
- The replacement must keep the method's parameters, return paths and final
  return.

Run `python -m pytest tests/test_cava_v10_t1.py -q`.
