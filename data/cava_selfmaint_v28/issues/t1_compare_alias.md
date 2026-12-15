# V28-T1 WeeklyReportArchive.compare aliases nested task_counts

Repair the first two statements (`left = self.get(left_id)` and
`right = self.get(right_id)`) of `WeeklyReportArchive.compare(...)` in
`src/atomzero/weekly_reports.py` with two region edits.

## Current defect

`get()` returns a top-level copy of an archive entry, but the nested
`task_counts` dict (and other nested values) remains the same object as the
archive's in-memory entry. `compare()` stores those shallow copies as
`left`/`right`; mutating `comparison["left"]["task_counts"]["open"]` or
`comparison["right"]["task_counts"]` changes the archive.

## Required behavior

- Both returned sides are independent snapshots: mutating nested dicts or
  lists in `comparison["left"]`/`comparison["right"]` must not change
  `archive.reports` entries.
- A stored non-mapping `task_counts` value is preserved and must not raise
  `AttributeError`/`TypeError`.
- Existing metrics, deltas, hash comparison, metadata keys and output shape
  remain unchanged.
- `compare()` must not mutate the archive or index file.
- Replace only the two `self.get(...)` assignment statements; keep the method
  signature and return shape. Do not change other methods.

Run `python -m pytest tests/test_cava_v28_t1.py -q`.
