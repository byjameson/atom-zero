# V38-T1 SkillRegistry.list shares nested trigger lists

Repair the `return` statement inside `SkillRegistry.list` in
`src/atomzero/skills.py` (`find:return [{key: value for key, value in`).

## Current defect

The list comprehension filters `_` keys but copies values by reference, so the
returned `triggers` list is the registry's list. A caller mutation changes
`self.skills`.

## Required behavior

- `list()` returns independent entries; the nested `triggers` list is a copy.
- The `_`-prefixed keys stay excluded; every public field (`name`,
  `description`, `triggers`, `prompt`, `system`, `use_context`, `max_chunks`,
  `provider`, `enabled`, `path`) keeps its value.
- The outer list is fresh on every call.
- Replace only the `return` statement; keep the method signature. Do not
  change `_validate_skill`, `from_dir` or other methods.

Run `python -m pytest tests/test_cava_v38_t1.py -q`.
