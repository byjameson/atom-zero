# skills._validate_recipe accepts non-string recipe names

In `src/atomzero/skills.py`, `_validate_recipe` computes
`name = str(data.get("name", "")).strip()`. JSON recipe names `null`,
numbers, and booleans are coerced to strings (`"None"`, `"123"`, `"-5"`,
`"True"`, `"False"`) and pass `[A-Za-z0-9_-]{1,64}`, so
`_validate_recipe` and `ChainRecipeRegistry.from_skills_dir` accept invalid
non-string recipe names.

Reject non-string recipe name values (null, numbers, booleans, lists/objects)
with `SkillError` while preserving whitespace trimming, valid string names,
duplicate detection, and all other recipe validation.
