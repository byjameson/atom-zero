# v17 reference validation

- Date: 2026-12-15
- Base: detached worktree of `b262db25` (the v17 pre-registration commit)
- Patch: `data/cava_selfmaint_v17/reference_patch.py`
- Hidden test: `data/cava_selfmaint_v17/hidden/test_t1.py`, copied to
  `tests/test_cava_v17_t1.py`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v17_t1.py -q
```

Result: **3 failed, 1 passed**:

- positive-offset timestamp sorted as newer than the later UTC entry;
- fractional/negative-offset case picked the earlier entry as latest;
- equal-instant entries broke the tie by raw timestamp string instead of
  `commit`;
- plain UTC behavior passed.

## 2. Reference fix

```
python data/cava_selfmaint_v17/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v17_t1.py -q
```

Result: **4 passed** in 0.38 s.

## 3. Existing product tests with the fix

```
python -m pytest tests/test_scoreboard.py -q
```

Result: **34 passed** in 3.38 s.

No agent run was started for this validation.
