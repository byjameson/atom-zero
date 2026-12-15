# V29-T1 WeeklyReportArchive.verify aliases nested entry values

Repair the nested `item = dict(entry)` statement inside `verify(...)` in
`src/atomzero/weekly_reports.py` with a single region edit.

## Current defect

`verify()` builds each result entry with a shallow `dict(entry)`. The nested
`task_counts` dict (and other nested values) remains the same object as the
archive's in-memory entry, so mutating
`result["entries"][0]["task_counts"]` changes `archive.reports[...]`.

## Required behavior

- Returned verification entries are independent snapshots: mutating nested
  dicts or lists on a returned entry must not change `archive.reports`.
- A stored non-mapping `task_counts` value is preserved and must not raise
  `AttributeError`/`TypeError`.
- Existing verification status, problems, summary counts, hashes, metadata
  keys and output shape remain unchanged.
- `verify()` must not mutate the archive or index file.
- Replace only the nested `item = dict(entry)` assignment; keep the method
  signature and return shape. Do not change other methods.

Run `python -m pytest tests/test_cava_v29_t1.py -q`.
