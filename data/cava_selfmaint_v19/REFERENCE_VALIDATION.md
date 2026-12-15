# v19 reference validation

- Date: 2026-12-15
- Base: detached worktree of `cd189355` (the v19 pre-registration commit)
- Patch: `data/cava_selfmaint_v19/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v19/hidden/test_t1.py`, copied to
  `tests/test_cava_v19_t1.py`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v19_t1.py -q
```

Result: **2 failed, 2 passed**:

- missing-status task due inside the window was dropped
  (`due_soon_count == 1` instead of `2`);
- the open-task pool omitted it (`open_task_count == 3` instead of `4`);
- the purity/idempotence test passed (input unchanged, repeated calls equal);
- the window/tag/sort test passed.

## 2. Reference fix

```
python data/cava_selfmaint_v19/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v19_t1.py -q
```

Result: **4 passed** in 0.70 s.

## 3. Existing product tests with the fix

```
python -m pytest tests/test_briefing.py -q
```

Result: **31 passed** in 3.33 s.

No agent run was started for this validation.
