# RESULT: Cava Agent self-maintenance gate v87 - 1/1

Status 2026-12-16: **v87 PASSED 1/1** in the VPS-relayed bounded unattended
session (v87-v89; `threshold 0`, `max-failures 2`).

- Base commit: `9149d9a4`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/proactive.py:_parse_due_date:find:return
  date.fromisoformat(text[:10])` (exact selector:
  `find:return date.fromisoformat(text[:10])`).
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v87/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 66.0 s, gate 71.9 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 14`.
- Model fix: in `_parse_due_date`'s `try` block, parse through
  `_parse_datetime(text)` first and return `parsed.date()` when not None, then
  fall back to the existing `date.fromisoformat(text[:10])` statement. All
  hidden tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/proactive.py` and regression test
  `test_proactive_parse_due_date_normalizes_offset_and_z_strings` added to
  `tests/test_real_issue_regressions.py`; targeted tests 132 passed.
- Session outcome: v87 1/1, v88 1/1, v89 1/1; pass_rate 1.0, wall 251.4 s,
  `stopped_reason: completed`; cleanup exit 0.
- Real-issue tally after v89: **45/67** (v87 1/1 -> 43/65, v89 1/1 -> 45/67
  with 44/66 after v88).

Artifacts: `data/cava_selfmaint_v87/results/`.
