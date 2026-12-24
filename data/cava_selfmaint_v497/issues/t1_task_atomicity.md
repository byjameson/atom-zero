# briefing.render_weekly_markdown task_counts mapping

In `src/atomzero/briefing.py`, `render_weekly_markdown()` reads `review.get('task_counts', {})` and calls `.get` on it; when `task_counts` is present but not a mapping (None, list, int, str, bool), rendering raises AttributeError.

A non-mapping `task_counts` value (None, list, int, str, bool) must be treated as an empty mapping so rendering succeeds without task-count lines; valid dicts (including non-int counts) and missing/None review handling stay unchanged.
