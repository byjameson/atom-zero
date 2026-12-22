# ChainRecipeRegistry.from_skills_dir leaks UnicodeDecodeError on non-UTF-8 recipes

In `src/atomzero/skills.py`, `from_skills_dir` catches only `(OSError, json.JSONDecodeError)` when reading recipe JSON with utf-8-sig, so a non-UTF-8 recipe (e.g. `b'\xff\xfe'`) leaks raw `UnicodeDecodeError` instead of `SkillError` naming the file.

`from_skills_dir` must add `UnicodeDecodeError` to the read/parse except tuple and wrap it in `SkillError(f"{path.name}: {exc}")`, preserving valid/malformed/duplicate/CLI behavior.
