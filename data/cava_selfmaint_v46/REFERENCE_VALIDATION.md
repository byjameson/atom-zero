# v46 reference validation

- Date: 2026-12-15
- Base: detached worktree of `a9d932ca` (the v46 pre-registration commit)
- Patch: `data/cava_selfmaint_v46/reference_patch.py` (one region)
- Hidden test: `data/cava_selfmaint_v46/hidden/test_t1.py`
- Region target:
  `src/atomzero/weekly_reports.py:WeeklyReportArchive.record:find:self._save()`

## 1. Regression proof on the base

Result: **1 failed, 2 passed**: after an injected `_save` failure the archive
kept the phantom entry. Success/id-reuse and missing-file tests passed.

## 2. Reference fix

Result: **3 passed** in 0.43 s.

## 3. Region selector smoke test

Replacing the `self._save()` call with the reload/re-raise block through the
harness region path produced **3 passed** in 0.55 s.

## 4. Gate orchestrator deep validation

```json
{
  "gate": "cava_selfmaint_v46",
  "problems": [],
  "base_commit": "a9d932ca",
  "base_passed": false,
  "reference_passed": true,
  "verdict": "ok"
}
```

## 5. Existing product tests with the fix

`tests/test_weekly_reports.py`: **13 passed**.

No agent run was started for this validation.
