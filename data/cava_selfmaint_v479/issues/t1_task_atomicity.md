# briefing._weekly_report_line task_counts mapping guard

In `src/atomzero/briefing.py`, `_weekly_report_line()` uses `item.get('task_counts', {})` without guarding a present-but-malformed value; `None`, list, int or str then reaches `counts.get('open', 0)` and raises AttributeError, crashing render_weekly_report_index on corrupt archive metadata.

Malformed `task_counts` (None/list/int/str) must be treated as empty and render 0 open without raising; valid dict counts (incl. missing open key), missing task_counts, missing/tag/exists markers and weekly report index rendering stay unchanged.
