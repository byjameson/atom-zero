# v12 reference validation

- Date: 2026-12-15
- Base: detached worktree of `780114f3` (the v12 pre-registration commit)
- Patch: `data/cava_selfmaint_v12/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v12/hidden/test_t1.py`, copied to
  `tests/test_cava_v12_t1.py`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v12_t1.py -q
```

Result: **1 failed, 2 passed**:

- `search(kind="document")` returned `[]` for a legacy document without a
  `doc_meta` row;
- the teacher filter and normal search/filter cases passed.

## 2. Reference fix

```
python data/cava_selfmaint_v12/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v12_t1.py -q
```

Result: **3 passed** in 0.82 s.

## 3. Region edit path

The same fix applied through
`apply_edit(..., action="replace_region", selector="stmt:24")` on the base
worktree also produced **3 passed** in 0.69 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_doc_memory.py -q
```

Result: **34 passed** in 2.44 s.

No agent run was started for this validation.
