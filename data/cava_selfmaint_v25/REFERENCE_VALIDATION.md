# v25 reference validation

- Date: 2026-12-15
- Base: detached worktree of `81ed17a7` (the v25 pre-registration commit)
- Patch: `data/cava_selfmaint_v25/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v25/hidden/test_t1.py`, copied to
  `tests/test_cava_v25_t1.py`
- Region target: `src/atomzero/doc_memory.py:rerank_hits:stmt:2`
- Preserve pre-check: `rerank_score=True`, `embedding_score=True`,
  `scored=True` in the old function source.

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v25_t1.py -q
```

Result: **2 failed, 2 passed**:

- query `"the of"` returned aliased input dicts; mutating result title changed
  `hits[0]["title"]`;
- mutating returned item changed `hits[0]["meta"]`;
- empty/k=0 and scored-path tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v25/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v25_t1.py -q
```

Result: **4 passed** in 0.68 s.

## 3. Region edit smoke test

`region_source(..., "rerank_hits", "stmt:2")` returned the early-return `if`
statement; applying the fenced replacement with `apply_edit(...,
"replace_region", ..., selector="stmt:2")` produced **4 passed** in 0.73 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_doc_memory.py -q
```

Result: **34 passed** in 2.45 s.

No agent run was started for this validation.
