# v11 reference validation

- Date: 2026-12-15
- Base: detached worktree of `6ac4e068` (the v11 pre-registration commit)
- Patch: `data/cava_selfmaint_v11/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v11/hidden/test_t1.py`, copied to
  `tests/test_cava_v11_t1.py`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v11_t1.py -q
```

Result: **2 failed, 2 passed**:

- `context(max_chars=10)` returned 22 characters;
- `context(max_chars=5)` returned 17 characters;
- the short/unchanged and empty-context cases passed.

## 2. Reference fix

```
python data/cava_selfmaint_v11/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v11_t1.py -q
```

Result: **4 passed** in 0.39 s.

## 3. Existing product tests with the fix

```
python -m pytest tests/test_conversation_memory.py -q
```

Result: **23 passed** in 5.70 s.

No agent run was started for this validation.
