# briefing.undo_delete_task_tag non-finite id overflow

In `src/atomzero/briefing.py`, `undo_delete_task_tag()` converts session and snapshot task ids with `int(...)` inside `except (TypeError, ValueError)`; non-finite JSON ids such as `1e400` load as `float('inf')` and raise `OverflowError`, escaping undo instead of being skipped like other malformed ids.

`undo_delete_task_tag()` must treat non-finite session/snapshot ids as invalid (skip without raising) while restoring valid ids; already/skipped counts, audit events and existing error messages stay unchanged.
