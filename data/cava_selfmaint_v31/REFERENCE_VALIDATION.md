# v31 reference validation

- Date: 2026-12-15
- Base: detached worktree of `16641634` (the v31 pre-registration commit)
- Patch: `data/cava_selfmaint_v31/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v31/hidden/test_t1.py`, copied to
  `tests/test_cava_v31_t1.py`
- Region target:
  `src/atomzero/jobs.py:JobSpec.from_dict:find:values = {key: value`
- Preserve pre-check: `allowed=True`, `missing=True`, `values=True` in the old
  `from_dict` method source.

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v31_t1.py -q
```

Result: **1 failed, 3 passed**: mutating the payload's `command` list changed
`spec.command`; the purity/round-trip, missing-field, and scalar tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v31/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v31_t1.py -q
```

Result: **4 passed** in 0.34 s.

## 3. Find-region smoke test

`region_source(..., "JobSpec", "from_dict",
"find:values = {key: value")` selected the dict-comprehension assignment;
applying the JSON deep-copy replacement produced **4 passed** in 0.28 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_jobs.py -q
```

Result: **23 passed** in 1.75 s.

No agent run was started for this validation.
