# v38 reference validation

- Date: 2026-12-15
- Base: detached worktree of `1d52e176` (the v38 pre-registration commit)
- Patch: `data/cava_selfmaint_v38/reference_patch.py` (one region)
- Hidden test: `data/cava_selfmaint_v38/hidden/test_t1.py`, copied to
  `tests/test_cava_v38_t1.py`
- Region target:
  `src/atomzero/skills.py:SkillRegistry.list:find:return [{key: value for key, value in`
- Preserve pre-check: `self.skills`, `startswith` and `value` in the old `list`
  method source (verified).

## 1. Regression proof on the base

```
python -m pytest tests/test_cava_v38_t1.py -q
```

Result: **2 failed, 1 passed**: mutating the returned `triggers` list changed
`registry.skills[0]["triggers"]` on the first and on a repeated `list()` call.
The shape/field test passed.

## 2. Reference fix

```
python data/cava_selfmaint_v38/reference_patch.py --repo <worktree>
python -m pytest tests/test_cava_v38_t1.py -q
```

Result: **3 passed** in 3.62 s.

## 3. Find-region smoke test

`region_source(..., "SkillRegistry", "list", "find:return [{key: value for key, value in")`
selected the whole `return [...]` statement; applying the JSON round-trip
replacement through the strict region path produced **3 passed** in 3.99 s.

## 4. Existing product tests with the fix

```
python -m pytest tests/test_skills.py -q
```

Result: **13 passed** in 30.79 s.

No agent run was started for this validation.
