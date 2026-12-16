# RESULT: Cava Agent self-maintenance gate v119 - 1/1

Status 2026-12-16: **v119 PASSED 1/1** in the VPS-relayed bounded unattended
session (v117-v119; `threshold 0`, `max-failures 2`).

- Base commit: `aae26e03`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/ml_safety.py:build_safety_filter:find:except (ModerationModelError, OSError, RuntimeError, ValueError):`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v119/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 76.0 s, gate 82.8 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 11`.
- Model fix: `ImportError` and `ModuleNotFoundError` were added to the except
  tuple, so an optional torch backend that raises on import falls back to the
  rule-based `SafetyFilter` instead of escaping; existing fallbacks unchanged.
  All hidden tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/ml_safety.py` and regression test
  `test_ml_safety_build_safety_filter_import_fallback` added to
  `tests/test_real_issue_regressions.py`; targeted tests 124 passed.
- Real-issue tally after v119: **63/97** (v118 62/96, v119 1/1).

Artifacts: `data/cava_selfmaint_v119/results/`.
