# v41 reference validation

- Date: 2026-12-15
- Base: detached worktree of `3010d36d` (the v41 pre-registration commit)
- Patch: `data/cava_selfmaint_v41/reference_patch.py` (three regions)
- Hidden test: `data/cava_selfmaint_v41/hidden/test_t1.py`
- Region targets:
  - `src/atomzero/briefing.py:overdue_view:find:tasks = _open_tasks(session_data)`
  - `src/atomzero/briefing.py:due_soon_view:find:tasks = _open_tasks(session_data)`
  - `src/atomzero/briefing.py:task_search_view:find:matches = sort_tasks(search_tasks(`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v41_t1.py -q
```

Result: **3 failed, 1 passed**: mutating `open_tasks`/`overdue_tasks`,
`open_tasks`/`due_soon_tasks`, and search `tasks` changed the session; the
counts/shape test passed.

## 2. Reference fix

Result: **4 passed** in 0.75 s.

## 3. Three-region find selector smoke test

All three assignments were selected and replaced in sequence through the
strict region path; the suite passed **4/4** in 0.81 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_briefing.py -q
```

Result: **31 passed** in 3.27 s.

No agent run was started for this validation.
