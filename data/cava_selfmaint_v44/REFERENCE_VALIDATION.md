# v44 reference validation

- Date: 2026-12-15
- Base: detached worktree of `b910770d` (the v44 pre-registration commit)
- Patch: `data/cava_selfmaint_v44/reference_patch.py` (three regions, two files)
- Hidden test: `data/cava_selfmaint_v44/hidden/test_t1.py`
- Region targets:
  - `src/atomzero/skills.py:SkillRegistry.__init__:find:self.skills = skills or []`
  - `src/atomzero/skills.py:ChainRecipeRegistry.__init__:find:self.recipes = recipes or []`
  - `src/atomzero/tool_registry.py:ToolRegistry.__init__:find:self.tools = tools or []`

## 1. Regression proof on the base

Result: **3 failed, 1 passed**: mutating the caller's list/entries changed the
cloned registries. The clone-behaviour test passed.

## 2. Reference fix

Result: **4 passed** in 0.78 s.

## 3. Gate orchestrator deep validation

```
python research/gate_loop.py --gate cava_selfmaint_v44 --validate
```

Result:

```json
{
  "gate": "cava_selfmaint_v44",
  "problems": [],
  "base_commit": "b910770d",
  "base_passed": false,
  "reference_passed": true,
  "verdict": "ok"
}
```

## 4. Existing product tests with the fix

`tests/test_skills.py` + `tests/test_tool_registry.py`: **16 passed**.

No agent run was started for this validation.
