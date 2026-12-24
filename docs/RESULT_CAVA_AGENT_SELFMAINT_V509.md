# RESULT: Cava Agent self-maintenance gate v509 - cava_selfmaint_v509 - 0/1 FAIL

Status 2026-12-24: Audit87 single-region gate `cava_selfmaint_v509`.
Frozen pre-registration: `docs/PREREG_CAVA_AGENT_SELFMAINT_V509.md`.
Base commit `69024a16`; selector `src/atomzero/contradictions.py:compare_sources:lines:471:545`.

- Task: `contradictions_compare_sources_nonfinite_max_claims` -
  `compare_sources()` converts `max_claims` with `int(max_claims)` but caught
  only `(TypeError, ValueError)`; non-finite values such as `float("inf")` or
  `float("nan")` raised a raw `OverflowError` instead of falling back to the
  default cap of 200 claims.
- Agent run: FAIL 0/1; hidden 0 passed, 12 failed; model_calls 3; edit_steps 2;
  diff_lines 0; elapsed 118.0s; wall_seconds 158.5; result file
  `data/cava_selfmaint_v509/results/t1/result.json`. Errors:
  `ValueError: shape check failed: return paths decreased (1 -> 0); final
  return/raise removed` (twice, on both edit attempts). No source change was
  shipped; workspace kept only `ISSUE.md` and the prepared test file.
- Reference fix: catch `OverflowError` alongside `(TypeError, ValueError)` in
  the `max_claims` conversion fallback so non-finite values use `max_claims =
  200`; finite values and comparisons unchanged.
- Closure: reference fix applied to main; hidden suite copied to
  `tests/test_contradictions_compare_sources_nonfinite_max_claims.py`; closure
  targeted tests 286 passed in 49.87s (exit 0, `tmp/targeted_after_v511.log`).
