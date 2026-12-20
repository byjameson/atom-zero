# skills._boolean raises ValueError instead of SkillError and crashes the CLI

In `src/atomzero/skills.py`, `_boolean` raises plain `ValueError` for invalid
boolean fields (`enabled`, `provider`, `use_context`, `carry_context`), while
every other skill validation failure raises `SkillError`. `SkillRegistry.from_dir`
and `ChainRecipeRegistry.from_skills_dir` therefore leak a raw `ValueError`,
and the skills CLI `main` only catches `SkillError` around those calls, so
malformed skill or recipe JSON produces an uncaught traceback instead of the
clean JSON error with exit code 1.

Make `_boolean` raise `SkillError` for invalid boolean values while keeping
valid string booleans (`"true"`, `"false"`, `"0"`, `"1"`, etc.) and the
existing validation behavior intact.
