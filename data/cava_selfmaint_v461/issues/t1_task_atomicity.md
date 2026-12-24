# briefing._task_tags None/falsy tag coercion

In `src/atomzero/briefing.py`, `_task_tags()` filters with `str(value).strip()` and renders `str(value)`, so None/False/0 tags become literal 'none'/'false'/'0' instead of being skipped (sibling helpers use `or ""`).

None/False/0 tag values must be skipped in `_task_tags()`, `_task_tag_label()` and `_tag_counts()`; truthy tags, case folding, leading '#' stripping, string splitting, numeric coercion and non-list handling stay unchanged.
