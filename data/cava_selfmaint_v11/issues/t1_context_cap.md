# V11-T1 context max-chars cap

Repair `ConversationMemory.context(...)` in
`src/atomzero/conversation_memory.py`.

## Current defect

The truncation branch slices the text to `max_chars` and then appends
`"\n[truncated]"`, so the result can exceed `max_chars` (for example
`max_chars=10` returns 22 characters).

## Required behavior

- The returned string must never exceed `max_chars`.
- Keep the `[truncated]` marker when the text is cut.
- For limits smaller than the marker, return a prefix of the marker that fits.
- Empty context stays `""`; a context that fits is returned unchanged.
- Keep the existing blocks, ordering, `include_ids` and search behavior.
- The replacement must keep the method's parameters, return paths and final
  return.

Run `python -m pytest tests/test_cava_v11_t1.py -q`.
