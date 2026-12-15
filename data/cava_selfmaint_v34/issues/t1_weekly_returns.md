# V34-T1 WeeklyReportArchive returns share nested task_counts

Repair two `return dict(entry)` statements in `src/atomzero/weekly_reports.py`
using two region edits:

1. `WeeklyReportArchive.record` — `find:return dict(entry)`
2. `WeeklyReportArchive.get` — `find:return dict(entry)`

## Current defect

Both returns copy the entry dict shallowly, so the nested `task_counts` dict is
shared with the entry stored in `self.reports`. A caller who mutates the
returned `task_counts` changes the archive state; the next `_save` would
persist the mutation.

## Required behavior

- `record()` returns an entry whose nested `task_counts` is independent of the
  stored entry; every field (`id`, `title`, `path`, `name`, `generated`,
  `exported_at`, `period_days`, `tag`, `task_counts`, `pending_gap_count`,
  `recent_source_count`, `entities`, `connections`, `size_bytes`, `sha256`)
  keeps its value.
- `get()` returns an independent copy; the not-found error is unchanged.
- Reads never mutate the archive; `self.reports` keeps its stored
  `task_counts` after callers mutate returned values.
- `_save`/`_load` behavior and the index format stay unchanged.
- Replace only the two `return dict(entry)` statements; keep method
  signatures. Do not change other methods.

Run `python -m pytest tests/test_cava_v34_t1.py -q`.
