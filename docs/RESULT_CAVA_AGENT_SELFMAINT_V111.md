# RESULT: Cava Agent self-maintenance gate v111 - 0/1

Status 2026-12-16: v111 failed **0/1** in the VPS-relayed bounded unattended
session (v111-v113; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `70c145fc`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/hungry.py:clean_question:find:return text[:300]`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v111/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 94.1 s, gate 99.9 s; model calls 3 (plan + edit + repair),
  edit steps 2; edit tests failed, repair raised
  `ValueError: edit produced no change`, `diff_lines: 14`.
- Failure mode: the model replaced the return with
  `text = text.rstrip()[:299].rstrip() + "?"; return text`. That keeps long
  questions within 300 characters and ending with `?`, but unconditionally
  appends another `?` to already-terminated short questions, so
  `clean_question("-  What   is   X?")` returned `"What is X??"` and the
  unchanged-behavior test failed. The repair output echoed prompt text and
  produced no change to the region.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix
  (`return text if len(text) <= 300 else text[:299].rstrip() + "?"`) applied
  to `src/atomzero/hungry.py` and regression test
  `test_hungry_clean_question_truncation_keeps_question_mark` added to
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Real-issue tally after v111: **58/89** (v110 58/88, v111 0/1).

Artifacts: `data/cava_selfmaint_v111/results/`.
