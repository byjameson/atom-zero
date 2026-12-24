# RESULT: Cava Agent self-maintenance gate v506 - cava_selfmaint_v506 - 0/1 FAIL

Status 2026-12-24: Audit86 single-region gate `cava_selfmaint_v506`.
Frozen pre-registration: `docs/PREREG_CAVA_AGENT_SELFMAINT_V506.md`.
Base commit `69024a16`; selector `src/atomzero/tool_registry.py:_validate_entry:lines:45:55`.

- Task: `tool_registry_validate_entry_provenance_type` - `_validate_entry()`
  did not reject a non-mapping `provenance` value with the established registry
  validation error.
- Agent run: FAIL 0/1; hidden 12 passed, 0 failed on the reference-fixed
  mirror; model_calls 3; edit_steps 2; diff_lines 26; elapsed 136.8s;
  wall_seconds 169.0; error `ValueError: edit produced no change`; result file
  `data/cava_selfmaint_v506/results/t1/result.json`.
- Reference fix: validate that a present `provenance` is a dict and raise the
  established `ToolRegistryError` otherwise; valid mapping provenance and
  omitted provenance are unchanged. Per protocol the reference fix is applied
  to main and recorded honestly despite the agent FAIL.
- Closure: reference fix applied to main; hidden suite copied to
  `tests/test_tool_registry_validate_entry_provenance_type.py`; closure
  targeted tests 172 passed in 22.00s (exit 0, `tmp/targeted_after_v507.log`).
