# V35-T1 ChainRecipeRegistry leaks recipes and step lists

Repair two regions in `src/atomzero/skills.py`:

1. `ChainRecipeRegistry.list` — `find:"steps": recipe["steps"],`
2. `ChainRecipeRegistry.get` — `find:return recipe`

## Current defect

`list()` builds a fresh dict but passes the stored `steps` list (a list of
dicts) by reference. `get()` returns the internal recipe dict directly. A
caller who mutates a returned step or top-level field changes the registry.

## Required behavior

- `list()` returns fresh recipes whose `steps` list and step dicts are
  independent copies; every field (`name`, `description`, `steps`,
  `carry_context`, `path`) keeps its value.
- `get(name)` returns an independent copy of the recipe; the
  `recipe not found` error is unchanged.
- Reads never mutate the registry; `self.recipes` keeps its original step
  values and `carry_context` after callers mutate returned values.
- Replace only the `steps` value in `list` and the `return` statement in
  `get`; keep method signatures. Do not change other methods.

Run `python -m pytest tests/test_cava_v35_t1.py -q`.
