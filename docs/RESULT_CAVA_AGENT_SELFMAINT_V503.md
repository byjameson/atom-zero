# RESULT: Cava Agent self-maintenance gate v503 - cava_selfmaint_v503 - 0/1 PASS (model FAIL; reference fix applied)

Status 2026-12-24: Audit85 single-region gate `cava_selfmaint_v503`. Frozen pre-registration: `docs/PREREG_CAVA_AGENT_SELFMAINT_V503.md` (base `69da7eca`, task not reused, body-only selector). Hidden tests: 12 tests in `data/cava_selfmaint_v503/hidden/test_t1.py`, validated fail-on-base and pass-on-reference (`research/gate_loop.py --validate` verdict `ok`).

- Slug: `relations_extract_relations_nonfinite_limit_overflow`
- Selector: `src/atomzero/relations.py:extract_relations:lines:123:126` (function-body lines only; no def/decorator/class)
- Defect: The limit normalizer catches only (TypeError, ValueError) around int(limit). limit=float('inf') / float('-inf') / Decimal('Infinity') raises OverflowError before docs is processed, breaking the established malformed-limit fallback limit=100.
- Reference fix: Add OverflowError to the existing exception tuple so non-finite conversions fall back to limit=100. Finite limits still clamp to 1..5000, NaN still raises ValueError, and huge finite ints still clamp to 5000.
- Gate result: Model run in bounded Lium session (base 69da7eca, Qwen2.5-Coder-14B-Instruct 4-bit nf4): **FAIL** 0/1, passed=false, exit_code=1, elapsed=229.6s, model_calls=4, edit_steps=2, errors=['ValueError: region block does not parse: invalid syntax (<unknown>, line 1)', 'ValueError: empty region block']; gate wall 265.0s. Pre-registered base_passed=false and reference_passed=true; hidden suite has 12 tests.

## Closure

The reference fix was applied to main (`python data/cava_selfmaint_v503/reference_patch.py --repo .`); the hidden suite was copied to `tests/test_relations_extract_relations_nonfinite_limit_overflow.py`. Targeted Audit85 suite (`test_curiosity*.py`, `test_calibrate*.py`, `test_plan_audit*.py`, `test_relations*.py`, including the four new files): **241 passed in 25.39s** (exit 0, `tmp/targeted_after_v500_v503.log`). Model failure is recorded honestly; the reference fix is included for closure and is not evidence of model capability. Frozen gate consumed once; no reuse or tuning.
