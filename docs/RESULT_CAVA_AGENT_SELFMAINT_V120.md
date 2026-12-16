# RESULT: Cava Agent self-maintenance gate v120 - 1/1

Status 2026-12-16: **v120 PASSED 1/1** in the VPS-relayed bounded unattended
session (v120-v122; `threshold 0`, `max-failures 2`).

- Base commit: `3253d5b8`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/self_code.py:_ast_code_findings:find:owner = func.value`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v120/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 80.7 s, gate 87.1 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 13`.
- Model fix: `owner = func.value if isinstance(func, ast.Attribute) else None`,
  so bare `now()`/`today()` calls no longer raise `AttributeError` and
  `audit_tree` completes; attribute clock calls are still flagged. All hidden
  tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/self_code.py` and regression test
  `test_self_code_audit_tree_ignores_bare_clock_calls` added to
  `tests/test_real_issue_regressions.py`; targeted tests 156 passed.
- Real-issue tally after v120: **64/98** (v119 63/97, v120 1/1).

Artifacts: `data/cava_selfmaint_v120/results/`.
