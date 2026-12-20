# execute_skill reports an empty-message provider exception as a success

In `src/atomzero/skills.py`, `execute_skill` (complete return statement on
lines 228-229) catches `Exception` from `generator(prompt)` and returns
`provider_error = str(exc)`. For exceptions with an empty message such as
`RuntimeError()`, `ValueError()` or `TimeoutError()`, `str(exc)` is `""` while
`reply` already says `Skill provider failed:`. The failure is then reported as
success: `_emit(result)` emits `{"ok": true, ...}` and returns exit code 0,
and `execute_chain` propagates an empty `provider_error`.

Replace the return statement so every provider exception produces a non-empty
`provider_error` (falling back to the exception class name when `str(exc)` is
empty) and a matching failure reply. Keep successful generator calls, template
(`provider=False`) results, missing-provider fallbacks and empty-answer results
unchanged.
