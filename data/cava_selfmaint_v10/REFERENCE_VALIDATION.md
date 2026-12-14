# v10 reference validation

- Date: 2026-12-15
- Base: detached worktree of `e5968f98` (the v10 pre-registration commit)
- Patch: `data/cava_selfmaint_v10/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v10/hidden/test_t1.py`, copied to
  `tests/test_cava_v10_t1.py`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v10_t1.py -q
```

Result: **2 failed**:

- `_active_by_key` returned `first` instead of `second` for same-second
  duplicate active rows;
- `add_record(..., "dup", ...)` returned `m_1` instead of `m_2`.

## 2. Reference fix

```
python data/cava_selfmaint_v10/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v10_t1.py -q
```

Result: **2 passed** in 0.20 s.

## 3. Existing product tests with the fix

```
python -m pytest tests/test_conversation_memory.py -q
```

Result: **23 passed** in 10.64 s.

No agent run was started for this validation.
