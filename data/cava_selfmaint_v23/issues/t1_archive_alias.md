# V23-T1 weekly report archive aliases caller task_counts

Repair the `counts = review.get("task_counts", {})` statement (top-level
statement 5) of `WeeklyReportArchive.record(...)` in
`src/atomzero/weekly_reports.py` with a region edit.

## Current defect

`record` stores and returns the caller's `task_counts` dict by reference.
Mutating `review["task_counts"]` after `record(...)` returns changes the
returned record and the archive's in-memory entry. The returned record and
stored metadata should be snapshots independent of later caller mutations.

## Required behavior

- With a `review` mapping containing `"task_counts": {"open": 1, ...}`,
  `entry = archive.record(report_path, review, exported_at=...)` returns the
  current metadata; mutating `review["task_counts"]["open"] = 99` afterwards
  must not change `entry["task_counts"]["open"]` or
  `archive.reports[0]["task_counts"]["open"]`.
- `record` itself must not mutate the review mapping.
- Existing record behavior stays unchanged: id allocation/reuse, title,
  path/name, generated/exported_at, period_days, tag, hash/size, graph counts,
  save-to-disk and max-entries trimming.
- Replace only the selected statement region; keep the method signature and
  return shape. Do not change other methods.

Run `python -m pytest tests/test_cava_v23_t1.py -q`.
