# v26 reference validation

- Date: 2026-12-15
- Base: detached worktree of `9043c5fd` (the v26 pre-registration commit)
- Patch: `data/cava_selfmaint_v26/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v26/hidden/test_t1.py`, copied to
  `tests/test_cava_v26_t1.py`
- Region target: `src/atomzero/claims.py:link_evidence:stmt:5`
- Preserve pre-check: `claim_id=True`, `support=True`, `status=True`,
  `evidence=True` in the old function source.

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v26_t1.py -q
```

Result: **2 failed, 2 passed**:

- appending to the returned item's `terms` mutated the input claim;
- appending to `numbers`/`entities`/`codes` mutated the input claim;
- normal linking and empty/non-mapping claims passed.

## 2. Reference fix

```
python data/cava_selfmaint_v26/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v26_t1.py -q
```

Result: **4 passed** in 0.64 s.

## 3. Region edit smoke test

`region_source(..., "link_evidence", "stmt:5")` returned the claim loop;
applying a fenced replacement of that loop with
`apply_edit(..., "replace_region", ..., selector="stmt:5")` produced
**4 passed** in 0.82 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_claims.py -q
```

Result: **13 passed** in 0.81 s.

No agent run was started for this validation.
