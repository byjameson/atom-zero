# v45 reference validation

- Date: 2026-12-15
- Base: detached worktree of `c94b1f0e` (the v45 pre-registration commit)
- Patch: `data/cava_selfmaint_v45/reference_patch.py` (one region)
- Hidden test: `data/cava_selfmaint_v45/hidden/test_t1.py`
- Region target:
  `src/atomzero/jobs.py:JobReceipt.from_dict:find:values = {key: value`

## 1. Regression proof on the base

Result: **1 failed, 3 passed**: mutating the payload's `outputs` dict changed
the receipt. Purity/round-trip, scalar-field and validation tests passed.

## 2. Reference fix

Result: **4 passed** in 1.02 s.

## 3. Gate orchestrator deep validation

```json
{
  "gate": "cava_selfmaint_v45",
  "problems": [],
  "base_commit": "c94b1f0e",
  "base_passed": false,
  "reference_passed": true,
  "verdict": "ok"
}
```

## 4. Existing product tests with the fix

`tests/test_jobs.py`: **23 passed** in 5.93 s.

No agent run was started for this validation.
