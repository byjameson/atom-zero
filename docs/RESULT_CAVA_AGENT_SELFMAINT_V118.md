# RESULT: Cava Agent self-maintenance gate v118 - 1/1

Status 2026-12-16: **v118 PASSED 1/1** in the VPS-relayed bounded unattended
session (v117-v119; `threshold 0`, `max-failures 2`).

- Base commit: `aae26e03`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/aisc_coverage.py:evidence_files:find:lstrip("./")`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v118/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 87.9 s, gate 95.0 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 15`.
- Model fix: normalize separators, then strip a single leading `./` prefix
  with `if normalized.startswith("./"): normalized = normalized[2:]`, so
  `.tools/check.py`, `.hidden.py` and `../shared/tool.py` keep their leading
  dots while plain `./src/...` still normalizes; dedup and order unchanged.
  All hidden tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/aisc_coverage.py` and regression test
  `test_aisc_coverage_evidence_files_preserve_dot_prefixes` added to
  `tests/test_real_issue_regressions.py`; targeted tests 124 passed.
- Real-issue tally after v118: **62/96** (v117 61/95, v118 1/1).

Artifacts: `data/cava_selfmaint_v118/results/`.
