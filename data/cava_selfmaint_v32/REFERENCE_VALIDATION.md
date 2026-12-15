# v32 reference validation

- Date: 2026-12-15
- Base: detached worktree of `a3fcf3ad` (the v32 pre-registration commit)
- Patch: `data/cava_selfmaint_v32/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v32/hidden/test_t1.py`, copied to
  `tests/test_cava_v32_t1.py`
- Region target:
  `src/atomzero/experts.py:ExpertManifest.from_dict:find:values = {key: value`
- Preserve pre-check: `allowed=True`, `missing=True`, `values=True` in the old
  method source.

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v32_t1.py -q
```

Result: **1 failed, 3 passed**: mutating `payload["evals"]`/`["hardware"]`
changed the constructed manifest; full-field, purity/round-trip, and
missing-field tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v32/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v32_t1.py -q
```

Result: **4 passed** in 0.33 s.

## 3. Find-region fallback smoke test

After applying the deep-copy replacement, the original
`find:values = {key: value` selector no longer matched exactly; the new
assignment-name fallback still selected the current `values = {key:
json.loads(...)}` statement and the tests passed **4/4** in 0.37 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_experts.py -q
```

Result: **14 passed** in 0.64 s.

No agent run was started for this validation.
