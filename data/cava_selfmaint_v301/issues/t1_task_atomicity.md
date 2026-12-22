# skills.SkillRegistry.from_dir leaks UnicodeDecodeError for non-UTF-8 skill JSON

In `src/atomzero/skills.py`, `SkillRegistry.from_dir` reads each `*.json` with `encoding="utf-8-sig"` but catches only `(OSError, json.JSONDecodeError)`; non-UTF-8 bytes raise `UnicodeDecodeError` instead of `SkillError`, and CLI validate/list leak a traceback instead of exit 1 with a JSON error.

`SkillRegistry.from_dir` must add `UnicodeDecodeError` to the invalid-file except tuple and raise `SkillError(f"{path.name}: {exc}")`, preserving valid UTF-8/BOM skills, malformed JSON/invalid-field errors, missing-directory handling and CLI behavior.
