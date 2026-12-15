# v27 reference validation

- Date: 2026-12-15
- Base: detached worktree of `5ade46b3` (the v27 pre-registration commit)
- Patch: `data/cava_selfmaint_v27/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v27/hidden/test_t1.py`, copied to
  `tests/test_cava_v27_t1.py`
- Region target: `src/atomzero/citation_gate.py:CitationGate.filter:stmt:8`
- Preserve pre-check: `accepted=True`, `probabilities=True`,
  `citation_probability=True` in the old method source.

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v27_t1.py -q
```

Result: **2 failed, 2 passed**:

- mutating `accepted[0]["meta"]` mutated the input hit's nested dict;
- mutating `accepted[0]["tags"]` mutated the input hit's nested list;
- filter behavior/metadata and input purity tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v27/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v27_t1.py -q
```

Result: **4 passed** in 0.36 s.

## 3. Region edit smoke test

`region_source(..., "CitationGate", "filter", "stmt:8")` returned the
accepted-hit loop; applying the fenced replacement with
`apply_edit(..., "replace_region", ..., selector="stmt:8")` produced
**4 passed** in 0.32 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_citation_gate.py -q
```

Result: **5 passed** in 0.84 s.

No agent run was started for this validation.
