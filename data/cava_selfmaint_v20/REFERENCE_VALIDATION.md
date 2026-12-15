# v20 reference validation

- Date: 2026-12-15
- Base: detached worktree of `b5f6b696` (the v20 pre-registration commit)
- Patch: `data/cava_selfmaint_v20/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v20/hidden/test_t1.py`, copied to
  `tests/test_cava_v20_t1.py`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v20_t1.py -q
```

Result: **2 failed, 2 passed**:

- a task completed `2026-11-18` was excluded from a review anchored at
  `2026-11-22` (`completed_recent == 0` instead of `1`);
- a source created `2026-11-18` was excluded from the same review
  (`recent_source_count == 0` instead of `1`);
- the purity/idempotence test passed;
- the window/output test passed.

## 2. Reference fix

```
python data/cava_selfmaint_v20/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v20_t1.py -q
```

Result: **4 passed** in 0.64 s.

## 3. Existing product tests with the fix

```
python -m pytest tests/test_briefing.py -q
```

Result: **31 passed** in 3.31 s. The base includes the deterministic
weekly-review fixture update (`tests/test_briefing.py`) that anchors the
existing recency fixture to the review date.

No agent run was started for this validation.
