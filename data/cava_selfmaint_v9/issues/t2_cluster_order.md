# V9-T2 cluster order

Repair `ConversationMemory.clusters(...)` in
`src/atomzero/conversation_memory.py`.

## Current defect

The query orders only by `valid_from DESC`; clusters created in the same second
tie and SQLite returns insertion order.

## Required behavior

- Add `rowid DESC` after `valid_from DESC`.
- Keep the `valid_to IS NULL` filter and the return shape.
- Same-second clusters must be newest first; an empty session returns `[]`.
- The repaired body must contain `rowid DESC`; the old body does not.

Run `python -m pytest tests/test_cava_v9_t2.py -q`.
