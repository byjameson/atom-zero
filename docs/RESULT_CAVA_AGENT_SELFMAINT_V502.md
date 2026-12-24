# RESULT: Cava Agent self-maintenance gate v502 - cava_selfmaint_v502 - 1/1 PASS

Status 2026-12-24: Audit85 single-region gate `cava_selfmaint_v502`. Frozen pre-registration: `docs/PREREG_CAVA_AGENT_SELFMAINT_V502.md` (base `69da7eca`, task not reused, body-only selector). Hidden tests: 12 tests in `data/cava_selfmaint_v502/hidden/test_t1.py`, validated fail-on-base and pass-on-reference (`research/gate_loop.py --validate` verdict `ok`).

- Slug: `plan_audit_load_session_plan_runs_deep_json_recursion`
- Selector: `src/atomzero/plan_audit.py:load_session_plan_runs:lines:155:157` (function-body lines only; no def/decorator/class)
- Defect: json.loads() on deeply nested valid JSON (e.g. '['*2000 + ']'*2000) raises RecursionError; load_session_plan_runs() does not convert it and main() only catches (OSError, ValueError), so malformed session memory leaks a traceback / wrong CLI behavior.
- Reference fix: Wrap the json.loads(read_text(...)) call with except RecursionError as exc: raise ValueError('session memory is not valid JSON') from exc. OSError, UnicodeDecodeError and ordinary JSONDecodeError paths remain unchanged.
- Gate result: Model run in bounded Lium session (base 69da7eca, Qwen2.5-Coder-14B-Instruct 4-bit nf4): **PASS** 1/1, passed=true, exit_code=0, elapsed=91.3s, model_calls=2, edit_steps=1, errors=[]; gate wall 144.3s. Pre-registered base_passed=false and reference_passed=true; hidden suite has 12 tests.

## Closure

The reference fix was applied to main (`python data/cava_selfmaint_v502/reference_patch.py --repo .`); the hidden suite was copied to `tests/test_plan_audit_load_session_plan_runs_deep_json_recursion.py`. Targeted Audit85 suite (`test_curiosity*.py`, `test_calibrate*.py`, `test_plan_audit*.py`, `test_relations*.py`, including the four new files): **241 passed in 25.39s** (exit 0, `tmp/targeted_after_v500_v503.log`). Model failure is recorded honestly; the reference fix is included for closure and is not evidence of model capability. Frozen gate consumed once; no reuse or tuning.
