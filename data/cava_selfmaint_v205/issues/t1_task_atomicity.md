# skills._validate_skill coerces non-string names instead of rejecting them

In `src/atomzero/skills.py`, `_validate_skill` computes
`name = str(data.get("name", "")).strip()`. JSON `name` values `null`, `123`,
`-5`, `true`, `false` are coerced to `"None"`, `"123"`, `"-5"`, `"True"`,
`"False"` and pass the `[A-Za-z0-9_-]{1,64}` regex, so
`_validate_skill`/`SkillRegistry.from_dir` accept invalid non-string names.

Reject non-string `name` values (null, numbers, booleans, lists/objects) with
`SkillError` while preserving whitespace trimming, valid string names,
duplicate detection, and all other skill validation.
