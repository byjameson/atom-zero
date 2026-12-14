# v9 reference validation

- Date: 2026-12-15
- Base: detached worktree of `0ffec87f` (the v9 pre-registration commit)
- Patch: `data/cava_selfmaint_v9/reference_patch.py`
- Hidden tests: `data/cava_selfmaint_v9/hidden/test_t1.py`,
  `test_t2.py`, copied to `tests/test_cava_v9_t1.py`,
  `tests/test_cava_v9_t2.py`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v9_t1.py tests/test_cava_v9_t2.py -q
```

Result: **2 failed, 2 passed**:

- FTS-miss fallback returned `['alpha', 'beta']` instead of
  `['beta', 'alpha']`;
- same-second clusters returned `['one', 'two']` instead of
  `['two', 'one']`;
- the normal FTS search and empty-cluster cases passed.

## 2. Reference fix

```
python data/cava_selfmaint_v9/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v9_t1.py tests/test_cava_v9_t2.py -q
```

Result: **4 passed** in 0.64 s.

## 3. Existing product tests with the fix

```
python -m pytest tests/test_conversation_memory.py -q
```

Result: **23 passed** in 5.90 s. The two fixes do not break the existing
memory behavior.

No agent run was started for this validation.
