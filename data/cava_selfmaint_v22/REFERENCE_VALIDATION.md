# v22 reference validation

- Date: 2026-12-15
- Base: detached worktree of `46a3a400` (the v22 pre-registration commit)
- Patch: `data/cava_selfmaint_v22/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v22/hidden/test_t1.py`, copied to
  `tests/test_cava_v22_t1.py`
- Region target: `src/atomzero/adapter_candidates.py:promote_candidate:stmt:24`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v22_t1.py -q
```

Result: **1 failed, 3 passed**:

- `promote_candidate(..., now=datetime(2026, 12, 15, 10, 0))` raised
  `TypeError: Object of type datetime is not JSON serializable`;
- string/`None` `now`, purity/record keys, and failing-gate-no-write passed.

## 2. Reference fix

```
python data/cava_selfmaint_v22/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v22_t1.py -q
```

Result: **4 passed** in 0.56 s.

## 3. Region edit smoke test

`region_source(..., "promote_candidate", "stmt:24")` returned
`stamp = now or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())`; applying
the fenced replacement with `apply_edit(..., "replace_region", ...,
selector="stmt:24")` produced **4 passed** in 0.54 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_adapter_candidates.py -q
```

Result: **32 passed** in 1.35 s.

No agent run was started for this validation.
