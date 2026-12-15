# v40 reference validation

- Date: 2026-12-15
- Base: detached worktree of `9a6002c1` (the v40 pre-registration commit)
- Patch: `data/cava_selfmaint_v40/reference_patch.py` (one region)
- Hidden test: `data/cava_selfmaint_v40/hidden/test_t1.py`, copied to
  `tests/test_cava_v40_t1.py`
- Region target:
  `src/atomzero/briefing.py:task_list_view:find:tasks = sort_tasks(tasks, sort)`
- Preserve pre-check: `sort_tasks` and `tasks` in the old source.

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v40_t1.py -q
```

Result: **1 failed, 2 passed**: mutating `view["tasks"][0]["priority"]` changed
the session task. Filter/shape and sort tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v40/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v40_t1.py -q
```

Result: **3 passed** in 0.66 s.

## 3. Find-region smoke test

The selector selected the `tasks = sort_tasks(tasks, sort)` assignment;
applying the JSON round-trip replacement produced **3 passed** in 0.81 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_briefing.py -q
```

Result: **31 passed** in 3.31 s.

No agent run was started for this validation.
