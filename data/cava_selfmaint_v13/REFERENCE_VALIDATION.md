# v13 reference validation

- Date: 2026-12-15
- Base: detached worktree of `4fecd09e` (the v13 pre-registration commit)
- Patch: `data/cava_selfmaint_v13/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v13/hidden/test_t1.py`, copied to
  `tests/test_cava_v13_t1.py`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v13_t1.py -q
```

Result: **2 failed, 1 passed**:

- `score_task(record, now=datetime(2026, 1, 5))` raised
  `TypeError: can't subtract offset-naive and offset-aware datetimes`;
- `rank_tasks(records, now=naive)` raised the same error;
- the default/aware case passed.

## 2. Reference fix

```
python data/cava_selfmaint_v13/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v13_t1.py -q
```

Result: **3 passed** in 0.33 s.

## 3. Existing product tests with the fix

```
python -m pytest tests/test_priority.py -q
```

Result: **9 passed** in 0.47 s.

No agent run was started for this validation.
