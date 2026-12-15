# v29 reference validation

- Date: 2026-12-15
- Base: detached worktree of `a00543d4` (the v29 pre-registration commit)
- Patch: `data/cava_selfmaint_v29/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v29/hidden/test_t1.py`, copied to
  `tests/test_cava_v29_t1.py`
- Region target:
  `src/atomzero/weekly_reports.py:WeeklyReportArchive.verify:find:item = dict(entry)`
- Preserve pre-check: `status=True`, `problems=True`, `sha256=True` in the
  old `verify` method source.

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v29_t1.py -q
```

Result: **1 failed, 3 passed**: mutating the returned entry's nested
`task_counts` changed `archive.reports`; the non-mapping fallback,
summary/status, and archive/index purity tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v29/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v29_t1.py -q
```

Result: **4 passed** in 0.48 s.

## 3. Find-region smoke test

`region_source(..., "WeeklyReportArchive", "verify",
"find:item = dict(entry)")` selected the nested assignment; applying the
JSON deep-copy replacement with `apply_edit(..., "replace_region", ...)`
produced **4 passed** in 0.49 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_weekly_reports.py -q
```

Result: **13 passed** in 1.30 s.

No agent run was started for this validation.
