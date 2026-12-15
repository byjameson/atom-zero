# v30 reference validation

- Date: 2026-12-15
- Base: detached worktree of `a959bb2b` (the v30 pre-registration commit)
- Patch: `data/cava_selfmaint_v30/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v30/hidden/test_t1.py`, copied to
  `tests/test_cava_v30_t1.py`
- Region target:
  `src/atomzero/weekly_reports.py:WeeklyReportArchive.repair:find:item = dict(entry)`
- Preserve pre-check: `status=True`, `sha256=True`, `repaired=True` in the old
  `repair` method source.

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v30_t1.py -q
```

Result: **1 failed, 3 passed**: mutating the returned entry's nested
`task_counts` changed `archive.reports`; the non-mapping fallback,
summary/status, and archive/index purity tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v30/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v30_t1.py -q
```

Result: **4 passed** in 0.40 s.

## 3. Find-region smoke test

`region_source(..., "WeeklyReportArchive", "repair",
"find:item = dict(entry)")` selected the nested assignment; applying the
JSON deep-copy replacement produced **4 passed** in 0.44 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_weekly_reports.py -q
```

Result: **13 passed** in 1.29 s.

No agent run was started for this validation.
