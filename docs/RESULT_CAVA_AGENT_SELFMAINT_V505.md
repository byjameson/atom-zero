# RESULT: Cava Agent self-maintenance gate v505 - cava_selfmaint_v505 - 1/1 PASS

Status 2026-12-24: Audit86 single-region gate `cava_selfmaint_v505`.
Frozen pre-registration: `docs/PREREG_CAVA_AGENT_SELFMAINT_V505.md`.
Base commit `69024a16`; selector `src/atomzero/recall_router.py:_facts:lines:156:160`.

- Task: `recall_router_facts_determiner_switch_override` - `_facts()` recorded
  a determiner/non-language word captured by the language-switch pattern as
  `language_switched`, overriding the real language fact.
- Agent run: PASS 1/1; hidden 12 passed, 0 failed; model_calls 2; edit_steps 1;
  diff_lines 17; elapsed 73.2s; wall_seconds 104.6; result file
  `data/cava_selfmaint_v505/results/t1/result.json`.
- Reference fix: skip candidates in `_NOT_A_LANGUAGE` before assigning
  `language_switched`; genuine language switches and other extracted facts are
  unchanged.
- Closure: reference fix applied to main; hidden suite copied to
  `tests/test_recall_router_facts_determiner_switch_override.py`; closure
  targeted tests 172 passed in 22.00s (exit 0, `tmp/targeted_after_v507.log`).
