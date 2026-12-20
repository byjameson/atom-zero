# tool_registry._validate_entry coerces name/version and leaks raw errors

In `src/atomzero/tool_registry.py`, `_validate_entry` coerces non-string names
with `str()` (`123 -> "123"`, `True -> "True"`, `0 -> "0"`), coerces
non-integer versions with `int()` (`True/False -> 1/0`, `1.5/3.0 -> 1/3`,
`"2" -> 2`), and leaks raw `TypeError`/`ValueError` for `version: null` or
`"x"` instead of raising `ToolRegistryError`.

`_validate_entry`/`ToolRegistry.from_dir` must require `name` to be a string
and `version` to be a non-bool integer (raising `ToolRegistryError`
otherwise), while preserving trimming, defaults, valid entries,
status/triggers/code/hash validation, and malformed JSON/non-object rejection.
