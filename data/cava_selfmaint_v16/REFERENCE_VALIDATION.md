# v16 reference validation

- Date: 2026-12-15
- Base: detached worktree of `ea031409` (the v16 pre-registration commit)
- Patch: `data/cava_selfmaint_v16/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v16/hidden/test_t1.py`, copied to
  `tests/test_cava_v16_t1.py`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v16_t1.py -q
```

Result: **3 failed, 1 passed**:

- `text` was cut mid-sentence while `sentences` kept all three;
- the first-sentence truncation case returned the full sentence;
- the max-sentences case returned a sentence absent from `text`;
- the non-truncated case passed.

## 2. Reference fix

```
python data/cava_selfmaint_v16/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v16_t1.py -q
```

Result: **4 passed** in 0.68 s.

## 3. Existing product tests with the fix

```
python -m pytest tests/test_doc_memory.py -q
```

Result: **34 passed** in 2.48 s.

No agent run was started for this validation.
