# v23 reference validation

- Date: 2026-12-15
- Base: detached worktree of `476ae6b3` (the v23 pre-registration commit)
- Patch: `data/cava_selfmaint_v23/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v23/hidden/test_t1.py`, copied to
  `tests/test_cava_v23_t1.py`
- Region target:
  `src/atomzero/weekly_reports.py:WeeklyReportArchive.record:stmt:5`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v23_t1.py -q
```

Result: **2 failed, 2 passed**:

- mutating `review["task_counts"]` changed the returned entry
  (`99 == 1` failed);
- the same mutation changed `archive.reports[0]["task_counts"]`;
- purity/metadata and id-reuse/fallback tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v23/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v23_t1.py -q
```

Result: **4 passed** in 0.47 s.

## 3. Region edit smoke test

`region_source(..., "WeeklyReportArchive", "record", "stmt:5")` returned
`counts = review.get("task_counts", {})`; applying the fenced replacement with
`apply_edit(..., "replace_region", ..., class_name="WeeklyReportArchive",
selector="stmt:5")` produced **4 passed** in 0.51 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_weekly_reports.py -q
```

Result: **13 passed** in 1.37 s.

No agent run was started for this validation.
