# v36 reference validation (harness gate)

- Date: 2026-12-15
- Base: detached worktree of `ddc8ea7e` (the v36 pre-registration commit)
- Patch: `data/cava_selfmaint_v36/reference_patch.py` (one region)
- Hidden test: `data/cava_selfmaint_v36/hidden/test_t1.py`, copied to
  `tests/test_cava_v36_t1.py`
- Region target:
  `research/cava_function_agent.py:apply_edit:find:except ValueError as exc:`
- Preserve pre-check: `replace_region`, `old_text`, `selector`, `block` in the
  old `apply_edit` source.

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v36_t1.py -q
```

Result: **2 failed, 1 passed**: a full class block was applied silently through
the `add_method` fallback, and a full method block raised a shape error, not a
region/statement error. The legitimate statement-block test passed.

## 2. Reference fix

```
python data/cava_selfmaint_v36/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v36_t1.py -q
```

Result: **3 passed** in 0.49 s.

## 3. Region selector smoke test

`region_source(..., "", "apply_edit", "find:except ValueError as exc:")`
selected the whole `try` statement; applying the direct
`new_text = replace_region(...)` block through the harness region path produced
**3 passed** in 0.46 s.

## 4. Existing harness tests with the fix

```
python -m pytest tests/test_guards.py tests/test_region_edit.py -q
```

Result: **24 passed** in 0.96 s.

No agent run was started for this validation.
