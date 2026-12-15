# v43 reference validation

- Date: 2026-12-15
- Base: detached worktree of `a115518e` (the v43 pre-registration commit)
- Patch: `data/cava_selfmaint_v43/reference_patch.py` (one region)
- Hidden test: `data/cava_selfmaint_v43/hidden/test_t1.py`
- Region target:
  `src/atomzero/skills.py:SkillRegistry.match:find:return best`
- Preserve pre-check: `best` and `self.skills` in the old `match` source.

## 1. Regression proof on the base

Result: **1 failed, 2 passed**: `match("alpha")` returned the internal skill
identity. Shape/None and matching-behaviour tests passed.

## 2. Reference fix

Result: **3 passed** in 1.83 s.

## 3. Gate orchestrator validation

```
python research/gate_loop.py --gate cava_selfmaint_v43 --validate
```

Result:

```json
{"gate": "cava_selfmaint_v43", "problems": []}
```

## 4. Existing product tests with the fix

```
python -m pytest tests/test_skills.py -q
```

Result: **13 passed** in 24.22 s.

No agent run was started for this validation.
