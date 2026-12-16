# delete_task_tag mutates tasks even when it fails with "tag is not used"

`delete_task_tag` in `src/atomzero/briefing.py` is supposed to remove one tag
from every task that uses it and raise `ValueError("tag '<tag>' is not used")`
when the tag is unused. Its loop, however, writes `task["tags"] = kept` and
`task["tag_removed"] = stamp` before it knows whether any task has an integer
id. If every tagged task has a non-integer/missing `id` (for example imported
or hand-edited session data), `updated` stays empty and the function raises
after it has already removed the tag from those tasks. No `tag_delete_undo`
record is written, so the caller cannot restore the change: a failed call has
mutated the session data.

Replace only the selected mutation loop (base lines 437-461, selector needle
`for task in tasks:`) with a two-phase version: collect the planned tag
removals and all existing counters/snapshot/updated bookkeeping first, raise
`ValueError(f"tag '{tag}' is not used")` before writing anything when `updated`
is empty, and only then apply `task["tags"]` and `task["tag_removed"]`.
Preserve `task_id`, status counting, integer-id detection, tag deduplication,
the undo snapshot, the tag audit record and the successful return shape. On a
successful delete, every task that used the tag must still lose it (including
a tagged task whose id is not an integer), and the undo snapshot must still
contain only integer-id tasks. The selected region is only this loop.
