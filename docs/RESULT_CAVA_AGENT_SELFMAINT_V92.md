# RESULT: Cava Agent self-maintenance gate v92 - 0/1

Status 2026-12-16: v92 failed **0/1** in the VPS-relayed bounded unattended
session (v90-v92; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `6dc876ec`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/briefing.py:task_list_view:find:stamp =
  (now.strftime("%Y-%m-%d %H:%M")`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v92/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 107.8 s, gate 113.6 s; model calls 3 (plan + edit + repair),
  edit steps 2, errors both times
  `ValueError: collateral change: preserved region token missing: time`,
  `diff_lines: 0`.
- Failure mode: both the first edit and the repair returned a two-branch stamp
  expression (`now.astimezone().strftime(...)` for aware datetimes else
  `now.strftime(...)`), omitting the required default branch
  `else str(now or time.strftime("%Y-%m-%d %H:%M"))`. Because the preserve list
  includes `time`, the region validator rejected both blocks before applying
  anything (`diff_lines: 0`); the hidden test stayed 1 failed / 1 passed.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/briefing.py` (`task_list_view` stamp converts aware datetimes
  with `astimezone()` and keeps the `time.strftime` default branch) with
  regression test
  `test_briefing_task_list_view_aware_generated_local_time` in
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Session outcome: v90 1/1, v91 1/1, v92 0/1; pass_rate 0.6667, wall 279.6 s,
  `stopped_reason: completed`; cleanup exit 0.
- Real-issue tally after v92: **47/70** (v90 1/1 -> 46/68, v91 1/1 -> 47/69,
  v92 0/1 -> 47/70).

Artifacts: `data/cava_selfmaint_v92/results/`.
