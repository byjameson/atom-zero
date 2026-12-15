# v18 reference validation

- Date: 2026-12-15
- Base: detached worktree of `11b932e7` (the v18 pre-registration commit)
- Patch: `data/cava_selfmaint_v18/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v18/hidden/test_t1.py`, copied to
  `tests/test_cava_v18_t1.py`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v18_t1.py -q
```

Result: **2 failed, 2 passed**:

- `status="all", due="overdue"` dropped the task without a `status` key
  (`count == 1` instead of `2`);
- `status="open", due="overdue"` dropped the same task;
- the purity/idempotence test passed (input unchanged, repeated calls equal);
- the existing-filter test passed.

## 2. Reference fix

```
python data/cava_selfmaint_v18/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v18_t1.py -q
```

Result: **4 passed** in 0.68 s.

## 3. Existing product tests with the fix

```
python -m pytest tests/test_briefing.py -q
```

Result: **31 passed** in 3.22 s.

No agent run was started for this validation.
