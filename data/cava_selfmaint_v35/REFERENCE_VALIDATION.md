# v35 reference validation

- Date: 2026-12-15
- Base: detached worktree of `c48d537d` (the v35 pre-registration commit)
- Patch: `data/cava_selfmaint_v35/reference_patch.py` (two regions)
- Hidden test: `data/cava_selfmaint_v35/hidden/test_t1.py`, copied to
  `tests/test_cava_v35_t1.py`
- Region targets:
  - `src/atomzero/skills.py:ChainRecipeRegistry.list:find:"steps": recipe["steps"],`
  - `src/atomzero/skills.py:ChainRecipeRegistry.get:find:return recipe`
- Preserve pre-check: `path` and `self.recipes` in `list`; `recipe not found`
  in `get` (all verified in the old method sources).

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v35_t1.py -q
```

Result: **2 failed, 2 passed**: mutating the returned `steps` entry changed
`registry.recipes[0]["steps"]`, and `get("flow")` returned the internal recipe
identity. Shape/field and not-found tests passed.

## 2. Reference fix

```
python data/cava_selfmaint_v35/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v35_t1.py -q
```

Result: **4 passed** in 0.69 s.

## 3. Two-region find selector smoke test

The list selector selected the whole `return [...]` statement (the `steps`
entry lives inside it); applying the JSON round-trip replacement still left
`find:return recipe` matching in `get`, and the second replacement produced
**4 passed** in 0.83 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_skills.py -q
```

Result: **13 passed** in 6.86 s.

No agent run was started for this validation.
