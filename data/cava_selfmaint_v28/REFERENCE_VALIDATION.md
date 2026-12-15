# v28 reference validation

- Date: 2026-12-15
- Base: detached worktree of `40cb1574` (the v28 pre-registration commit)
- Patch: `data/cava_selfmaint_v28/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v28/hidden/test_t1.py`, copied to
  `tests/test_cava_v28_t1.py`
- Region targets:
  `src/atomzero/weekly_reports.py:WeeklyReportArchive.compare:stmt:1` and
  `stmt:2`
- Preserve pre-check: `task_counts=True`, `delta=True`, `sha256=True` in the
  old `compare` method source.

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v28_t1.py -q
```

Result: **1 failed, 3 passed**:

- mutating `comparison["right"]["task_counts"]` changed the archive entry
  (the second `get()` shallow copy remains aliased after the second reload);
- the left-side, non-mapping fallback, and metrics/purity tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v28/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v28_t1.py -q
```

Result: **4 passed** in 0.53 s.

## 3. Region edit smoke test

Both `stmt:1` and `stmt:2` selected a single assignment; applying
`json.loads(json.dumps(self.get(...)))` replacements with two
`apply_edit(..., "replace_region", ...)` calls produced **4 passed** in
0.43 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_weekly_reports.py -q
```

Result: **13 passed** in 1.25 s.

No agent run was started for this validation.
