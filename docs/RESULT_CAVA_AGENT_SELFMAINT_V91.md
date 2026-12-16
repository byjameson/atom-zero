# RESULT: Cava Agent self-maintenance gate v91 - 1/1

Status 2026-12-16: **v91 PASSED 1/1** in the VPS-relayed bounded unattended
session (v90-v92; `threshold 0`, `max-failures 2`).

- Base commit: `6dc876ec`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/briefing.py:task_tag_view:find:stamp = (now.strftime("%Y-%m-%d %H:%M")`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v91/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 89.8 s, gate 95.4 s; model calls 2 (plan + edit), edit steps
  1, errors none, `diff_lines: 15`.
- Model fix: in `task_tag_view`, the stamp expression formats aware datetimes
  with `now.astimezone().strftime("%Y-%m-%d %H:%M")`, keeps naive datetimes
  formatted directly and keeps explicit/default string branches unchanged.
  All hidden tests passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/briefing.py` and regression test
  `test_briefing_task_tag_view_aware_generated_local_time` added to
  `tests/test_real_issue_regressions.py`; targeted tests 132 passed.
- Real-issue tally after v91: **47/69** (v90 1/1 -> 46/68, v91 1/1 -> 47/69).

Artifacts: `data/cava_selfmaint_v91/results/`.
