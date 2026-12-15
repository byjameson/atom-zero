# V44-T1 registry constructors alias the caller's list

Repair three constructor assignments:

1. `SkillRegistry.__init__` — `find:self.skills = skills or []`
2. `ChainRecipeRegistry.__init__` — `find:self.recipes = recipes or []`
3. `ToolRegistry.__init__` — `find:self.tools = tools or []`

## Current defect

Each constructor keeps the caller's list object (and the entry dicts) by
reference. A caller who mutates the list after construction changes the
registry.

## Required behavior

- Each constructor stores an independent list of independent entry dicts (deep
  copy). `None`/empty still yields an empty list.
- Clone behaviour is preserved: `list()`, `match()`/`get()` and `save()` still
  work.
- Replace only the three assignments; keep signatures and `directory`
  handling. Do not change other methods.

Run `python -m pytest tests/test_cava_v44_t1.py -q`.
