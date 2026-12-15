# V30-T1 WeeklyReportArchive.repair aliases nested entry values

Repair the nested `item = dict(entry)` statement inside `repair(...)` in
`src/atomzero/weekly_reports.py` with a single region edit.

## Current defect

`repair()` builds each result entry with a shallow `dict(entry)`. The nested
`task_counts` dict (and other nested values) remains the same object as the
archive's in-memory entry, so mutating
`result["entries"][0]["task_counts"]` changes `archive.reports[...]`.

## Required behavior

- Returned repair entries are independent snapshots: mutating nested dicts or
  lists on a returned entry must not change `archive.reports`.
- A stored non-mapping `task_counts` value is preserved and must not raise
  `AttributeError`/`TypeError`.
- Existing repair status, summary counts, repaired metadata, hashes, output
  keys and output shape remain unchanged.
- `repair()` must not mutate the archive or index file when no metadata needs
  repair (and must keep its existing save behavior when a repair occurs).
- Replace only the nested `item = dict(entry)` assignment; keep the method
  signature and return shape. Do not change other methods.

Run `python -m pytest tests/test_cava_v30_t1.py -q`.
