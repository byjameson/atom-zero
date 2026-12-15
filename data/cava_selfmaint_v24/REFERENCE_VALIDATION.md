# v24 reference validation

- Date: 2026-12-15
- Base: detached worktree of `5fa4e051` (the v24 pre-registration commit)
- Patch: `data/cava_selfmaint_v24/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v24/hidden/test_t1.py`, copied to
  `tests/test_cava_v24_t1.py`
- Region target: `src/atomzero/weekly_reports.py:WeeklyReportArchive.list:stmt:7`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v24_t1.py -q
```

Result: **1 failed, 3 passed**:

- mutating `items[0]["task_counts"]["open"]` changed
  `archive.reports[0]["task_counts"]["open"]` (`99 == 1` failed);
- non-mapping `task_counts`, filters/order/limit/exists, and index purity
  passed.

## 2. Reference fix

```
python data/cava_selfmaint_v24/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v24_t1.py -q
```

Result: **4 passed** in 0.56 s.

## 3. Region edit smoke test

`region_source(..., "WeeklyReportArchive", "list", "stmt:7")` returned the
`with self._lock:` block; applying the fenced replacement with
`apply_edit(..., "replace_region", ..., selector="stmt:7")` produced
**4 passed** in 0.53 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_weekly_reports.py -q
```

Result: **13 passed** in 1.24 s.

No agent run was started for this validation.
