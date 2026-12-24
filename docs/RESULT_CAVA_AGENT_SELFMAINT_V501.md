# RESULT: Cava Agent self-maintenance gate v501 - cava_selfmaint_v501 - 1/1 PASS

Status 2026-12-24: Audit85 single-region gate `cava_selfmaint_v501`. Frozen pre-registration: `docs/PREREG_CAVA_AGENT_SELFMAINT_V501.md` (base `69da7eca`, task not reused, body-only selector). Hidden tests: 12 tests in `data/cava_selfmaint_v501/hidden/test_t1.py`, validated fail-on-base and pass-on-reference (`research/gate_loop.py --validate` verdict `ok`).

- Slug: `calibrate_recommend_threshold_nonfinite_bound_overflow`
- Selector: `src/atomzero/calibrate.py:recommend_threshold:lines:227:230` (function-body lines only; no def/decorator/class)
- Defect: Bounds validation converts values with float(value) but catches only (TypeError, ValueError). Numeric values such as target_precision=10**400 raise OverflowError instead of the required ValueError('invalid <name>: <value!r>').
- Reference fix: Catch (TypeError, ValueError, OverflowError) for the invalid-bound conversion path so huge integers produce the established ValueError; finite values, NaN/inf checks, bool rejection and range checks are unchanged.
- Gate result: Model run in bounded Lium session (base 69da7eca, Qwen2.5-Coder-14B-Instruct 4-bit nf4): **PASS** 1/1, passed=true, exit_code=0, elapsed=105.5s, model_calls=2, edit_steps=1, errors=[]; gate wall 148.4s. Pre-registered base_passed=false and reference_passed=true; hidden suite has 12 tests.

## Closure

The reference fix was applied to main (`python data/cava_selfmaint_v501/reference_patch.py --repo .`); the hidden suite was copied to `tests/test_calibrate_recommend_threshold_nonfinite_bound_overflow.py`. Targeted Audit85 suite (`test_curiosity*.py`, `test_calibrate*.py`, `test_plan_audit*.py`, `test_relations*.py`, including the four new files): **241 passed in 25.39s** (exit 0, `tmp/targeted_after_v500_v503.log`). Model failure is recorded honestly; the reference fix is included for closure and is not evidence of model capability. Frozen gate consumed once; no reuse or tuning.
