# v34 reference validation

- Date: 2026-12-15
- Base: detached worktree of `c5683dd0` (the v34 pre-registration commit)
- Patch: `data/cava_selfmaint_v34/reference_patch.py` (two regions)
- Hidden test: `data/cava_selfmaint_v34/hidden/test_t1.py`, copied to
  `tests/test_cava_v34_t1.py`
- Region targets:
  - `src/atomzero/weekly_reports.py:WeeklyReportArchive.record:find:return dict(entry)`
  - `src/atomzero/weekly_reports.py:WeeklyReportArchive.get:find:return dict(entry)`
- Preserve pre-check: `task_counts` and `self.reports` in `record`;
  `report_id` in `get` (all verified in the old method sources).

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v34_t1.py -q
```

Result: **2 failed, 2 passed**: mutating the return of `record()` or `get()`
changed the `task_counts` dict stored in `archive.reports`. Field/id-reuse and
shape/not-found tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v34/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v34_t1.py -q
```

Result: **4 passed** in 0.47 s.

## 3. Two-region find selector smoke test

`region_source` selected `return dict(entry)` in both methods; applying the
JSON round-trip replacement to `record` first still left the `get` selector
matching, and applying the second replacement produced **4 passed** in 0.36 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_weekly_reports.py -q
```

Result: **13 passed** in 1.29 s.

No agent run was started for this validation.
