# v39 reference validation

- Date: 2026-12-15
- Base: detached worktree of `0d11c279` (the v39 pre-registration commit)
- Patch: `data/cava_selfmaint_v39/reference_patch.py` (one region)
- Hidden test: `data/cava_selfmaint_v39/hidden/test_t1.py`, copied to
  `tests/test_cava_v39_t1.py`
- Region target:
  `src/atomzero/weekly_reports.py:WeeklyReportArchive.keep_preview:find:return [dict(item) for item in removed]`
- Preserve pre-check: `removed` and `_keep_split` in the old method source.

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v39_t1.py -q
```

Result: **1 failed, 2 passed**: mutating a preview's `task_counts` changed the
matching entry in `archive.reports`. Shape and no-removal tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v39/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v39_t1.py -q
```

Result: **3 passed** in 0.48 s.

## 3. Find-region smoke test

`region_source(..., "WeeklyReportArchive", "keep_preview",
"find:return [dict(item) for item in removed]")` selected the return
statement; the JSON round-trip replacement produced **3 passed** in 0.44 s.

## 4. Existing product tests with the fix

Covered by the weekly-reports suite from v34/v28 (`13 passed` at that time);
the fix does not touch other methods.

No agent run was started for this validation.
