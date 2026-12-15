# V39-T1 keep_preview returns share nested task_counts

Repair the `return` statement inside `WeeklyReportArchive.keep_preview` in
`src/atomzero/weekly_reports.py`
(`find:return [dict(item) for item in removed]`).

## Current defect

The entries are shallow copies of the archive's removed entries; mutating a
preview's `task_counts` changes `self.reports` (and the next `_save` would
persist it).

## Required behavior

- `keep_preview(limit)` returns independent entries; nested `task_counts` is a
  copy.
- Every field (`id`, `title`, `path`, `name`, `generated`, `exported_at`,
  `period_days`, `tag`, `task_counts`, `pending_gap_count`,
  `recent_source_count`, `entities`, `connections`, `size_bytes`, `sha256`)
  keeps its value.
- The preview still reports the entries `keep(limit)` would remove, newest
  first; it does not remove anything.
- Replace only the `return` statement; keep the method signature. Do not
  change `_keep_split`, `keep` or other methods.

Run `python -m pytest tests/test_cava_v39_t1.py -q`.
