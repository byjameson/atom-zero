# v42 reference validation (harness gate)

- Date: 2026-12-15
- Base: detached worktree of `e99c02e3` (the v42 pre-registration commit)
- Patch: `data/cava_selfmaint_v42/reference_patch.py` (one region)
- Hidden test: `data/cava_selfmaint_v42/hidden/test_t1.py`
- Region target:
  `research/cava_function_agent.py:extract_region_block:find:body = textwrap.dedent(`

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v42_t1.py -q
```

Result: **3 failed**: the echo line stayed in the block, an echo-only block did
not raise, and `apply_edit` wrote `find:item = 1` into the file.

## 2. Reference fix

```
python data/cava_selfmaint_v42/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v42_t1.py -q
```

Result: **3 passed** in 0.48 s.

## 3. Region selector smoke test

The selector selected the `body = textwrap.dedent(...)` assignment; applying
the echo-filter replacement through the harness region path produced
**3 passed** in 0.46 s.

## 4. Existing harness tests with the fix

`tests/test_guards.py` + `tests/test_region_edit.py`: **26 passed** (from the
earlier v41-base run; the change only adds a line filter).

No agent run was started for this validation.
