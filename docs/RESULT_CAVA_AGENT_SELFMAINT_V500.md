# RESULT: Cava Agent self-maintenance gate v500 - cava_selfmaint_v500 - 0/1 PASS (model FAIL; reference fix applied)

Status 2026-12-24: Audit85 single-region gate `cava_selfmaint_v500`. Frozen pre-registration: `docs/PREREG_CAVA_AGENT_SELFMAINT_V500.md` (base `69da7eca`, task not reused, body-only selector). Hidden tests: 12 tests in `data/cava_selfmaint_v500/hidden/test_t1.py`, validated fail-on-base and pass-on-reference (`research/gate_loop.py --validate` verdict `ok`).

- Slug: `curiosity_propose_from_gaps_nonfinite_count_overflow`
- Selector: `src/atomzero/curiosity.py:propose_from_gaps:lines:36:39` (function-body lines only; no def/decorator/class)
- Defect: gap_count() catches only (TypeError, ValueError) around int(gap.get('count', 1)); non-finite numeric inputs such as float('inf') / Decimal('Infinity') raise OverflowError and escape propose_from_gaps instead of falling back to count=1.
- Reference fix: Widen the handler to except (TypeError, ValueError, OverflowError): return 1. Finite counts and existing TypeError/ValueError fallback remain unchanged; huge finite ints still clamp normally.
- Gate result: Model run in bounded Lium session (base 69da7eca, Qwen2.5-Coder-14B-Instruct 4-bit nf4): **FAIL** 0/1, passed=false, exit_code=1, elapsed=159.4s, model_calls=4, edit_steps=2, errors=['ValueError: edit produced no change']; gate wall 214.8s. Pre-registered base_passed=false and reference_passed=true; hidden suite has 12 tests.

## Closure

The reference fix was applied to main (`python data/cava_selfmaint_v500/reference_patch.py --repo .`); the hidden suite was copied to `tests/test_curiosity_propose_from_gaps_nonfinite_count_overflow.py`. Targeted Audit85 suite (`test_curiosity*.py`, `test_calibrate*.py`, `test_plan_audit*.py`, `test_relations*.py`, including the four new files): **241 passed in 25.39s** (exit 0, `tmp/targeted_after_v500_v503.log`). Model failure is recorded honestly; the reference fix is included for closure and is not evidence of model capability. Frozen gate consumed once; no reuse or tuning.
