# RESULT: Cava Agent self-maintenance gate v99 - 1/1

Status 2026-12-16: **v99 PASSED 1/1** in the VPS-relayed bounded unattended
session (v99-v101; `threshold 0`, `max-failures 2`).

- Base commit: `b20e50fc`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/version_diff.py:_render:find:Document diff:`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v99/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 79.2 s, gate 85.1 s; model calls 2 (plan + edit), edit
  steps 1, errors none, `diff_lines: 13`.
- Model fix: `_render` formats the `~` field with
  `len(report['changes']['changed'])` instead of the boolean summary flag.
  All hidden tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/version_diff.py` and regression test
  `test_version_diff_render_reports_changed_block_count` added to
  `tests/test_real_issue_regressions.py`; targeted tests 178 passed.
- Real-issue tally after v99: **53/77** (v98 52/76, v99 1/1).

Artifacts: `data/cava_selfmaint_v99/results/`.
