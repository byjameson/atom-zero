# v14 reference validation

- Date: 2026-12-15
- Base: detached worktree of `ba01c465` (the v14 pre-registration commit)
- Patch: `data/cava_selfmaint_v14/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v14/hidden/test_t1.py`, copied to
  `tests/test_cava_v14_t1.py`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v14_t1.py -q
```

Result: **2 failed**:

- `grounded_answer("alpha", [])` returned `refused=False`;
- `grounded_answer("alpha", [], max_context_chars=500)` returned
  `refused=False`.

## 2. Reference fix

```
python data/cava_selfmaint_v14/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v14_t1.py -q
```

Result: **2 passed** in 0.66 s.

## 3. Region edit path

The same early-guard block applied through
`apply_edit(..., action="replace_region", selector="stmt:1")` on the base
worktree also produced **2 passed** in 0.68 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_doc_memory.py tests/test_citation_gate.py \
  tests/test_answerability_gate.py tests/test_context_budget.py -q
```

Result: **49 passed** in 3.34 s.

No agent run was started for this validation.
