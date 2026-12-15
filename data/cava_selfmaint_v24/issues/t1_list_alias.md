# V24-T1 weekly report list returns shallow-copied nested task_counts

Repair the `with self._lock:` block (top-level statement 7) of
`WeeklyReportArchive.list(...)` in `src/atomzero/weekly_reports.py` with a
region edit.

## Current defect

`item = dict(entry)` copies only the top level. A returned list item's nested
`task_counts` dict still aliases the archive's in-memory entry, so mutating
`items[0]["task_counts"]["open"]` changes
`archive.reports[0]["task_counts"]["open"]`.

## Required behavior

- Returned items must not alias nested mappings/lists in archive entries:
  mutating `items[0]["task_counts"]["open"]` after `list()` must leave
  `archive.reports[0]["task_counts"]["open"]` unchanged.
- A stored entry with a non-mapping `task_counts` value (for example
  `"not-a-mapping"`) must still be returned unchanged and must not raise
  `AttributeError`/`TypeError`.
- Existing filtering, limit, order (`newest`/`oldest`/`largest`), tag,
  `exists` flag, metadata keys and return shape remain unchanged.
- `list()` must not mutate the archive contents or index file.
- Replace only the selected `with self._lock:` region block; keep the method
  signature and return shape. Do not change other methods.

Run `python -m pytest tests/test_cava_v24_t1.py -q`.
